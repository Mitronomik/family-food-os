"""Publish reviewed School2022 prepared-portion profiles to an existing catalogue."""

from app.seed.school2022_prepared_portions import publish_school2022_prepared_portions

from scripts.publish_mr_prepared_minerals import run_publication


def main():
    return run_publication(publish_school2022_prepared_portions, __doc__)


if __name__ == "__main__":
    raise SystemExit(main())
