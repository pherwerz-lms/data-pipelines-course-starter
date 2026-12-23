"""Does the API still keep its promise? Every landed record is checked against contracts/deliveries.json."""

import json

from jsonschema import Draft202012Validator, FormatChecker

from pipeline.places import HOME, landing_file


class ContractBroken(Exception):
    """The source sends something else than what was agreed. Trying again does not help."""


def check_deliveries(day):
    contract = json.loads((HOME / "contracts" / "deliveries.json").read_text(encoding="utf-8"))
    checker = Draft202012Validator(contract, format_checker=FormatChecker())
    count, bad, first = 0, 0, ""
    with open(landing_file("deliveries", day, "deliveries.jsonl"), encoding="utf-8") as file:
        for line in file:
            record = json.loads(line)
            count += 1
            problem = next(checker.iter_errors(record), None)
            if problem:
                bad += 1
                first = first or f"{record.get('delivery_id')}, {problem.json_path}: {problem.message}"
    if bad:
        raise ContractBroken(f"{bad} of {count} records break the contract. The first is {first}")
    print(f"{count} records keep the contract")
    return count
