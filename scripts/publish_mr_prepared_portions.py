"""Apply the approved prepared-portion fat and thiamin decisions to an existing local catalogue."""

from app.seed.mr_prepared_portions import publish_mr_prepared_portions

from scripts.publish_mr_prepared_minerals import run_publication


def main():
    return run_publication(publish_mr_prepared_portions, __doc__)


if __name__ == "__main__":
    raise SystemExit(main())
