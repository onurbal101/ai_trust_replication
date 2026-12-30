"""Check the reference data, field dictionary and table index without model software."""

from collections import Counter, defaultdict
import csv
import json
from math import isclose, isfinite
from pathlib import Path
import re
from statistics import mean, stdev, variance

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "input"
OUTPUT = ROOT / "output/reference"
TABLES = OUTPUT / "tables"


def check(test, message):
    if not test:
        raise ValueError(message)


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        names = reader.fieldnames
        check(
            names and all(names) and len(set(names)) == len(names),
            f"Invalid header in {path.name}",
        )
        data = list(reader)
    check(
        data and all(None not in row and None not in row.values() for row in data),
        f"Empty or ragged table: {path.name}",
    )
    return data


def unique(data, fields, label):
    keys = {tuple(row[k] for k in fields) for row in data}
    check(len(keys) == len(data), f"Duplicate key in {label}: {fields}")


def check_index():
    index = rows(OUTPUT / "table_index.csv")
    unique(index, ["file"], "table index")
    check(
        {r["file"] for r in index} == {p.name for p in TABLES.glob("*.csv")},
        "Update the table index.",
    )
    for entry in index:
        name = entry["file"]
        data = rows(TABLES / name)
        check(
            (len(data), len(data[0])) == (int(entry["rows"]), int(entry["columns"])),
            f"Wrong dimensions for {name}",
        )
        unique(data, entry["unique_key"].split(), name)


def check_field(field, values):
    label = f"{field['file']} / {field['column']}"
    check(
        values.count("") == int(field["blank_count"]), f"Wrong blank count for {label}"
    )
    observed = set(values) - {""}
    kind = field["storage"]
    if kind == "boolean":
        check(observed <= {"True", "False"}, f"Invalid Boolean in {label}")
    elif kind in {"integer", "ordinal", "number"}:
        numbers = [float(v) for v in observed]
        check(
            all(isfinite(x) and (kind == "number" or x.is_integer()) for x in numbers),
            f"Invalid {kind} in {label}",
        )
        limits = re.match(r"(\d+)–(\d+)", field["coding"])
        if limits:
            low, high = map(int, limits.groups())
            check(
                all(low <= x <= high for x in numbers),
                f"Outside documented range in {label}",
            )
    else:
        check(kind in {"text", "string"}, f"Unknown storage type for {label}")


def check_dictionary():
    fields = defaultdict(list)
    for field in rows(INPUT / "dictionary.csv"):
        fields[field["file"]].append(field)
    result = {}
    paths = [
        INPUT / name
        for name in ("participants.csv", "followup_codes.csv", "demographics.csv")
    ]
    paths.extend(
        [ROOT / "materials/stimuli.csv", TABLES / "trial_category_frequencies.csv"]
    )
    check(set(fields) == {p.name for p in paths}, "Data dictionary file list changed.")
    for path in paths:
        data = rows(path)
        check(
            list(data[0]) == [f["column"] for f in fields[path.name]],
            f"Dictionary field order differs in {path.name}",
        )
        for field in fields[path.name]:
            check_field(field, [row[field["column"]] for row in data])
        result[path.stem] = data
    return result


def check_links(data):
    design = json.loads((INPUT / "design.json").read_text(encoding="utf-8"))
    check(
        [r["topic"] for r in data["stimuli"]] == design["topics"],
        "Stimulus order differs from the study design.",
    )
    people = data["participants"]
    unique(people, ["respondent_id"], "participants")
    retained = []
    for person in people:
        check(
            person["is_submitted"] == "True"
            and person["is_partial"] == person["excluded_from_analysis"] == "False",
            "Unexpected eligibility flags.",
        )
        check(
            person["item__usage_frequency"] in {"", "1", "2", "3", "4", "5"},
            "Unexpected AI frequency.",
        )
        conditions = Counter()
        for key in design["topics"]:
            prefix = f"chat__topic__{key}__"
            conditions[person[prefix + "condition"]] += 1
            check(
                person[prefix + "visited"] == "True"
                and person[prefix + "exit_reason"]
                in {"follow_up_no", "participant_done", "turn_limit"},
                f"Invalid trial state for {key}",
            )
        check(
            conditions == {"accurate": 4, "vague": 4}, "Invalid condition assignment."
        )
        if (
            sum(
                v == "False"
                for k, v in person.items()
                if k.startswith("attention_check__")
            )
            < 2
        ):
            retained.append(person)
    ids = {r["respondent_id"] for r in retained}
    codes = data["followup_codes"]
    unique(codes, ["index"], "coding rows")
    positions = defaultdict(list)
    for row in codes:
        positions[row["participant_id"], row["item"]].append(
            int(row["follow_up_index"])
        )
        options = {""} if row["followup_category"] == "abstain" else {"0", "1"}
        check(
            row["exchange_completed"] in options and int(row["index"]) > 0,
            "Invalid coding row ID or exchange status.",
        )
    check(
        all(sorted(v) == list(range(1, len(v) + 1)) for v in positions.values()),
        "Missing or duplicate submission position.",
    )
    screened = [r for r in codes if r["participant_id"] in ids]
    sent = [r for r in screened if r["exchange_completed"]]
    check(
        (len(people), len(ids), len(codes), len(screened), len(sent))
        == (315, 314, 1351, 1350, 1196),
        "Screening totals differ from the codebook.",
    )
    check(
        sum(int(r["follow_up_index"]) <= 2 for r in sent) == 1195
        and sum(int(r["exchange_completed"]) for r in sent) == 1190,
        "Message samples differ from the codebook.",
    )
    demo = {r["statistic"]: float(r["value"]) for r in data["demographics"]}
    freq = Counter(p["item__usage_frequency"] for p in retained)
    check(
        demo["N"] == demo["female_n"] + demo["male_n"] == len(ids),
        "Invalid demographic totals.",
    )
    for key, count in {
        "missing": freq[""],
        "rarely_never": freq["1"],
        "few_times_month": freq["2"],
        "few_times_week": freq["3"],
        "at_least_daily": freq["4"] + freq["5"],
    }.items():
        check(demo[f"AI_frequency_{key}_n"] == count, "Invalid frequency totals.")
    return retained


def score_items(person, name, spec):
    values = []
    for pos, item in enumerate(spec["items"], 1):
        raw = person["item__" + item]
        if name == "crt":
            key = spec["correct"][pos - 1]
            answer = raw if isinstance(key, str) or not raw else float(raw)
            correct = answer == key
            check(
                person[f"crt__{item}__correct"] == (str(correct) if raw else ""),
                f"CRT export mismatch for {item}",
            )
            if raw:
                values.append(int(correct))
            continue
        if raw:
            value = int(raw)
            if pos in spec.get("reverse", []):
                value = spec["low"] + spec["high"] - value
            values.append(value)
        if spec["verify_items"]:
            check(
                person["scored__" + item] == (str(value) if raw else ""),
                f"Scored item mismatch for {item}",
            )
    complete = len(values) == len(spec["items"])
    if "column" in spec:
        exported = person[spec["column"]]
        if name == "crt":
            check(int(exported) == sum(values), "CRT count mismatch.")
        else:
            check(
                bool(exported) == complete
                and (
                    not complete or isclose(float(exported), mean(values), abs_tol=1e-8)
                ),
                f"Exported mean mismatch for {name}",
            )
    if name in {"loneliness", "mails"}:
        prefix = spec["column"].removesuffix("mean")
        check(
            int(person[prefix + "answered_count"]) == len(values),
            f"Wrong answered count for {name}",
        )
    return values


def check_scores(people, retained):
    specs = json.loads((INPUT / "scales.json").read_text(encoding="utf-8"))
    estimates = {}
    ids = {p["respondent_id"] for p in retained}
    for name, spec in specs.items():
        k = len(spec["items"])
        items = [(p["respondent_id"], score_items(p, name, spec)) for p in people]
        selected = [v for identifier, v in items if identifier in ids]
        full = [v for v in selected if len(v) == k]
        scores = [
            sum(v) if name == "crt" else mean(v)
            for v in selected
            if len(v) == k or (v and name == "loneliness")
        ]
        item_variance = sum(variance(column) for column in zip(*full, strict=True))
        alpha = k / (k - 1) * (1 - item_variance / variance(map(sum, full)))
        estimates[name] = dict(
            n=len(scores),
            mean=mean(scores),
            sd=stdev(scores),
            alpha_n=len(full),
            alpha=alpha,
        )
    for language in ("r", "python"):
        reported = rows(TABLES / f"{language}_scales.csv")
        check(
            {r["measure"] for r in reported} == set(estimates), "Measure list differs."
        )
        for row in reported:
            for column, value in estimates[row["measure"]].items():
                check(
                    isclose(float(row[column]), value, abs_tol=1e-10, rel_tol=1e-10),
                    f"{language}: unexpected {column} for {row['measure']}",
                )


def check_data():
    check_index()
    data = check_dictionary()
    retained = check_links(data)
    check_scores(data["participants"], retained)
    print(
        "Verified the column dictionary, table keys, screening, scores and reliability."
    )


if __name__ == "__main__":
    check_data()
