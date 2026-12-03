"""Pantry stock and observations available only on the synthetic test server."""

import asyncio
import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from app.domain.pantry import PantryLocation
from app.persistence.sqlalchemy_core.pantry_composition import create_pantry_service
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.engine import Engine


def seed_pantry(
    engine: Engine, first: UUID, second: UUID, carrot: UUID, milk: UUID, egg: UUID
) -> None:
    pantry = create_pantry_service(engine)
    pantry.add_stock(
        first,
        food_ingredient_id=carrot,
        quantity="125.750",
        unit="g",
        location=PantryLocation.PANTRY,
        expires_on=date(2027, 1, 21),
    )
    pantry.add_stock(
        first,
        food_ingredient_id=carrot,
        quantity="40.125",
        unit="g",
        location=PantryLocation.FREEZER,
    )
    pantry.add_stock(
        first,
        food_ingredient_id=milk,
        quantity="250.500",
        unit="ml",
        location=PantryLocation.FRIDGE,
        estimated=True,
        purchased_on=date(2027, 1, 10),
        opened_on=date(2027, 1, 12),
        expires_on=date(2027, 1, 17),
    )
    pantry.add_stock(
        first,
        food_ingredient_id=egg,
        quantity="1.375",
        unit="pcs",
        location=PantryLocation.FRIDGE,
    )
    pantry.add_stock(
        second,
        food_ingredient_id=carrot,
        quantity="18.250",
        unit="g",
        location=PantryLocation.FRIDGE,
    )


class ReadFault(BaseModel):
    path: str
    mode: Literal["fail", "hold", "missing_name"]


@dataclass
class ActiveFault:
    request: ReadFault
    released: asyncio.Event = field(default_factory=asyncio.Event)
    claimed: bool = False


def install_pantry_controls(app: FastAPI, database: Path) -> None:
    prefix = "/__e2e/pantry"
    observations: list[dict[str, str]] = []
    faults: dict[UUID, ActiveFault] = {}

    @app.get(prefix + "/snapshot", include_in_schema=False)
    def snapshot():
        # One read transaction includes every column of every item and movement.
        with closing(
            sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
        ) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("BEGIN")
            return {
                "items": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM pantry_items ORDER BY id"
                    )
                ],
                "movements": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM pantry_movements ORDER BY id"
                    )
                ],
            }

    @app.get(prefix + "/requests", include_in_schema=False)
    async def requests():
        return {"requests": observations}

    @app.post(prefix + "/controls", include_in_schema=False)
    async def arm(spec: ReadFault):
        match spec.path.split("/"):
            case ["", "api", "food-ingredients", identifier]:
                pass
            case ["", "api", "households", identifier, "pantry", "items"] if (
                spec.mode != "missing_name"
            ):
                pass
            case _:
                raise HTTPException(422, "Expected a Pantry or catalogue read path")
        try:
            if str(UUID(identifier)) != identifier:
                raise ValueError
        except ValueError:
            raise HTTPException(422, "Expected canonical UUID") from None
        if any(f.request.path == spec.path and not f.claimed for f in faults.values()):
            raise HTTPException(409, "A pending fault already owns this path")
        fault_id = uuid4()
        faults[fault_id] = ActiveFault(spec)
        return {"id": fault_id}

    @app.delete(prefix + "/controls/{fault_id}", include_in_schema=False)
    async def release(fault_id: UUID):
        fault = faults.pop(fault_id, None)
        if fault is not None:
            fault.released.set()
        return {"released": fault is not None}

    @app.middleware("http")
    async def observe(request: Request, call_next):
        path = request.url.path
        if not path.startswith("/api/"):
            return await call_next(request)
        observations.append({"method": request.method, "path": path})
        fault = next(
            (
                value
                for value in faults.values()
                if not value.claimed and value.request.path == path
            ),
            None,
        )
        if request.method != "GET" or fault is None:
            return await call_next(request)
        # Claim before awaiting: a retry or a second tab cannot consume this fault twice.
        fault.claimed = True
        if fault.request.mode == "fail":
            return JSONResponse({}, status_code=503)
        if fault.request.mode == "hold":
            try:
                await asyncio.wait_for(fault.released.wait(), timeout=20)
            except TimeoutError:
                return JSONResponse({}, status_code=504)
            return await call_next(request)
        response = await call_next(request)
        if response.status_code != 200:
            return response
        # Keep the actual food identity/status and remove only its Russian label.
        body = json.loads(b"".join([part async for part in response.body_iterator]))
        body.pop("canonical_name")
        return JSONResponse(body)
