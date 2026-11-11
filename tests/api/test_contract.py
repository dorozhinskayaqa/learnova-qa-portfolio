"""Synthetic QA lab scenarios with independent expected outcomes."""
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from tests.support.cases import online_case, seminar_case

pytestmark = pytest.mark.api
CONTRACT = json.loads((Path(__file__).parents[2] / "docs/openapi.json").read_text())


def validate(name, payload):
    schema = CONTRACT["components"]["schemas"][name]
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)


def test_successful_checkout_matches_order_contract(seeded):
    response = seeded(seminar_case('ticket_only')).checkout("seminar:sem-1", 2)
    assert response.status_code == 201
    validate("Order", response.json())


def test_registration_matches_contract(seeded):
    response = seeded(seminar_case('member_eligible')).register("sem-1")
    assert response.status_code == 201
    validate("Registration", response.json())


def test_online_access_matches_contract(seeded):
    sc, pid = online_case('credit_offer')
    response = seeded(sc).online_access(pid, "credits")
    assert response.status_code == 201
    validate("Access", response.json())


def test_validation_error_matches_contract(seeded):
    response = seeded(seminar_case('ticket_only')).checkout("seminar:sem-1", "bad")
    assert response.status_code == 422
    validate("Error", response.json())


def test_field_errors_match_contract(seeded):
    response = seeded(seminar_case('full')).lead(form="waiting_list", item_id="sem-1", name="", email="bad")
    assert response.status_code == 422
    validate("LeadErrors", response.json())


def test_wishlist_matches_contract(seeded):
    response = seeded(seminar_case('ticket_only')).add_to_wishlist("sem-1")
    assert response.status_code == 201
    validate("Wishlist", response.json())


def test_contract_schemas_are_valid_json_schema():
    for schema in CONTRACT["components"]["schemas"].values():
        Draft202012Validator.check_schema(schema)
