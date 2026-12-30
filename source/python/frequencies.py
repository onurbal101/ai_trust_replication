"""Reconstruct the screening-independent trial table from the two study exports."""

import csv
from collections import Counter, defaultdict

from inputs import require


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def trial_rows(settings):
    topics = dict(zip(settings["topic_labels"], settings["topics"], strict=True))
    counts = defaultdict(Counter)
    categories = [name for name in settings["categories"] if name != "other"] + [
        "other"
    ]
    for entry in read_rows(settings["paths"]["coding"]):
        key = entry["participant_id"], entry["item"], entry["condition"]
        category = entry["followup_category"]
        require(category in categories, "Unknown category in the coding file.")
        counts[key][category] += 1
    seen = set()
    for person in read_rows(settings["paths"]["people"]):
        identifier = person["respondent_id"]
        require(
            identifier and identifier not in seen, "Missing or duplicate participant."
        )
        seen.add(identifier)
        for item, topic in sorted(topics.items()):
            prefix = f"chat__topic__{topic}__"
            condition = {"accurate": "informative", "vague": "vague"}[
                person[prefix + "condition"]
            ]
            choice = {"yes": 1, "no": 0}[person[prefix + "follow_up"]]
            codes = counts.pop((identifier, item, condition), Counter())
            require(bool(codes) == bool(choice), "Follow-up choice and codes disagree.")
            require(not codes["abstain"] or codes.total() == 1, "Invalid abstention.")
            yield dict(
                participant_id=identifier,
                item=item,
                condition=condition,
                rating=person[prefix + "rating"],
                has_followup=choice,
                **{name: codes[name] for name in categories},
                total_followups=codes.total() - codes["abstain"],
                total_incl_abstain=codes.total(),
            )
    require(not counts, "Codes have an unmatched participant, topic or condition.")


def write_trials(settings, destination):
    rows = list(trial_rows(settings))
    require(rows, "Cannot write an empty trial table.")
    with destination.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
