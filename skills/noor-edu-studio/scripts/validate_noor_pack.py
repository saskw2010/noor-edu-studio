"""Auto-Linter for Noor Arena curriculum packs (`noor-pack/`).

Validates:
- skills-tree.json: required metadata, units -> chapters -> skills, unique skillId, difficultyRange.
- *.bank.json (or bank.json): unique id, valid skillId link, difficulty (L1..L4), question type,
  timeLimitSec (10..180), review status, Arabic stem & remediation, valid answer structure.
- generators.json (optional): unique generatorId, valid skillId link, variables, formula, stepsAr.
- Coverage warnings for skills with fewer than 3 questions or missing L3/L4 challenge items.

Usage:
  python validate_noor_pack.py --pack-dir books/<slug>/noor-pack
  python validate_noor_pack.py --self-test
"""
import argparse
import json
import pathlib
import sys
from collections import defaultdict

VALID_DIFFS = {"L1", "L2", "L3", "L4"}
VALID_TYPES = {"mcq", "tf", "fill", "order", "match", "classify"}
VALID_STATUSES = {"Draft", "Reviewed", "Approved"}


def validate_pack_data(skills_tree, banks, generators=None):
    """Validate parsed JSON objects and return (errors, warnings, stats)."""
    errors = []
    warnings = []
    skill_ids = set()

    # 1) skills-tree.json
    if not isinstance(skills_tree, dict):
        errors.append("skills-tree.json: root must be a JSON object")
        return errors, warnings, {}

    for key in ("bookSlug", "subject", "grade", "units"):
        if not skills_tree.get(key):
            errors.append(f"skills-tree.json: missing or empty required field '{key}'")

    units = skills_tree.get("units", [])
    if not isinstance(units, list):
        errors.append("skills-tree.json: 'units' must be a list")
        units = []

    for ui, unit in enumerate(units):
        uid = unit.get("unitId", f"units[{ui}]")
        if not unit.get("title"):
            errors.append(f"skills-tree.json: {uid} missing 'title'")
        chapters = unit.get("chapters", [])
        if not isinstance(chapters, list):
            errors.append(f"skills-tree.json: {uid}.chapters must be a list")
            continue
        for ci, ch in enumerate(chapters):
            cid = ch.get("chapterId", f"{uid}.chapters[{ci}]")
            if not ch.get("title"):
                errors.append(f"skills-tree.json: {cid} missing 'title'")
            skills = ch.get("skills", [])
            if not isinstance(skills, list) or not skills:
                warnings.append(f"skills-tree.json: {cid} has no skills")
                continue
            for si, sk in enumerate(skills):
                sid = sk.get("skillId")
                loc = f"skills-tree.json:{cid}.skills[{si}]"
                if not sid or not isinstance(sid, str):
                    errors.append(f"{loc}: missing string 'skillId'")
                    continue
                if sid in skill_ids:
                    errors.append(f"{loc}: duplicate skillId '{sid}'")
                skill_ids.add(sid)
                for req in ("title", "chapterId", "beatId"):
                    if not sk.get(req):
                        errors.append(f"{loc} ({sid}): missing '{req}'")
                dr = sk.get("difficultyRange")
                if not isinstance(dr, list) or not dr or any(d not in VALID_DIFFS for d in dr):
                    errors.append(f"{loc} ({sid}): 'difficultyRange' must be non-empty list from {sorted(VALID_DIFFS)}")

    # 2) Question banks (*.bank.json / bank.json)
    q_ids = set()
    skill_counts = defaultdict(int)
    skill_hard = defaultdict(int)
    total_q = 0

    for fname, bank in banks:
        items = bank.get("questions") if isinstance(bank, dict) else bank
        if not isinstance(items, list):
            errors.append(f"{fname}: expected list of questions or object with 'questions' array")
            continue
        bank_mcq_answers = defaultdict(int)
        bank_mcq_total = 0
        for idx, q in enumerate(items):
            total_q += 1
            loc = f"{fname}[{idx}]"
            if not isinstance(q, dict):
                errors.append(f"{loc}: question must be an object")
                continue
            qid = q.get("id")
            if not qid or not isinstance(qid, str):
                errors.append(f"{loc}: missing string 'id'")
            elif qid in q_ids:
                errors.append(f"{loc}: duplicate question id '{qid}'")
            else:
                q_ids.add(qid)
                loc = f"{fname}({qid})"

            sid = q.get("skillId")
            if not sid or sid not in skill_ids:
                errors.append(f"{loc}: skillId '{sid}' not found in skills-tree.json")
            else:
                skill_counts[sid] += 1

            diff = q.get("difficulty")
            if diff not in VALID_DIFFS:
                errors.append(f"{loc}: invalid difficulty '{diff}' (expected one of {sorted(VALID_DIFFS)})")
            elif sid in skill_ids and diff in ("L3", "L4"):
                skill_hard[sid] += 1

            qtype = q.get("type")
            if qtype not in VALID_TYPES:
                errors.append(f"{loc}: invalid type '{qtype}' (expected one of {sorted(VALID_TYPES)})")

            tls = q.get("timeLimitSec")
            if not isinstance(tls, (int, float)) or not (10 <= tls <= 180):
                errors.append(f"{loc}: 'timeLimitSec' must be a number in [10, 180], got {tls!r}")

            status = q.get("status")
            if status not in VALID_STATUSES:
                errors.append(f"{loc}: invalid status '{status}' (expected one of {sorted(VALID_STATUSES)})")

            stem = q.get("stem")
            if not isinstance(stem, str) or not stem.strip():
                errors.append(f"{loc}: missing non-empty 'stem'")

            rem = q.get("remediation")
            if not isinstance(rem, str) or not rem.strip():
                errors.append(f"{loc}: missing non-empty 'remediation' explanation")

            if qtype == "mcq":
                opts = q.get("options")
                ai = q.get("answerIndex")
                if not isinstance(opts, list) or not (3 <= len(opts) <= 4):
                    errors.append(f"{loc}: mcq requires 3-4 'options'")
                else:
                    clean_opts = [o.strip() for o in opts if isinstance(o, str) and o.strip()]
                    if len(clean_opts) != len(opts):
                        errors.append(f"{loc}: mcq options must all be non-empty strings")
                    elif len(set(clean_opts)) != len(clean_opts):
                        errors.append(f"{loc}: mcq contains duplicate options")
                    if not isinstance(ai, int) or isinstance(ai, bool) or not (0 <= ai < len(opts)):
                        errors.append(f"{loc}: mcq 'answerIndex' must be int in [0, {len(opts) - 1}], got {ai!r}")
                    else:
                        bank_mcq_answers[ai] += 1
                        bank_mcq_total += 1
            elif qtype in ("tf", "fill", "order", "match", "classify"):
                if "answer" not in q or q.get("answer") in (None, "", []):
                    errors.append(f"{loc}: type '{qtype}' requires non-empty 'answer'")

        if bank_mcq_total >= 5 and len(bank_mcq_answers) == 1:
            only_idx = next(iter(bank_mcq_answers.keys()))
            errors.append(f"bias: {fname} has all {bank_mcq_total} MCQs at answerIndex={only_idx}")
        elif bank_mcq_total >= 8:
            top_idx, top_cnt = max(bank_mcq_answers.items(), key=lambda kv: kv[1])
            pct = (top_cnt / bank_mcq_total) * 100.0
            if pct > 65.0:
                warnings.append(f"bias: {fname} has {pct:.0f}% of MCQs at answerIndex={top_idx} ({top_cnt}/{bank_mcq_total})")

    # 3) Optional generators.json
    gen_ids = set()
    total_gen = 0
    if generators is not None:
        gitems = generators.get("generators") if isinstance(generators, dict) else generators
        if not isinstance(gitems, list):
            errors.append("generators.json: expected list or object with 'generators' array")
        else:
            for idx, g in enumerate(gitems):
                total_gen += 1
                loc = f"generators.json[{idx}]"
                if not isinstance(g, dict):
                    errors.append(f"{loc}: generator must be an object")
                    continue
                gid = g.get("generatorId")
                if not gid or not isinstance(gid, str):
                    errors.append(f"{loc}: missing string 'generatorId'")
                elif gid in gen_ids:
                    errors.append(f"{loc}: duplicate generatorId '{gid}'")
                else:
                    gen_ids.add(gid)
                    loc = f"generators.json({gid})"

                sid = g.get("skillId")
                if not sid or sid not in skill_ids:
                    errors.append(f"{loc}: skillId '{sid}' not found in skills-tree.json")
                if g.get("difficulty") not in VALID_DIFFS:
                    errors.append(f"{loc}: invalid difficulty '{g.get('difficulty')}'")
                for req in ("templateAr", "formula", "unit", "stepsAr"):
                    if not isinstance(g.get(req), str) or not g.get(req).strip():
                        errors.append(f"{loc}: missing non-empty string '{req}'")
                vars_obj = g.get("variables")
                if not isinstance(vars_obj, dict) or not vars_obj:
                    errors.append(f"{loc}: 'variables' must be a non-empty object")

    # 4) Coverage warnings
    for sid in sorted(skill_ids):
        cnt = skill_counts[sid]
        if cnt < 3:
            warnings.append(f"coverage: skill '{sid}' has only {cnt} question(s) (recommended >= 3)")
        if skill_hard[sid] == 0:
            warnings.append(f"coverage: skill '{sid}' has no L3/L4 challenge questions")

    stats = {
        "skills": len(skill_ids),
        "questions": total_q,
        "generators": total_gen,
        "banks": len(banks),
    }
    return errors, warnings, stats


def run_self_test():
    valid_tree = {
        "bookSlug": "demo-book",
        "subject": "علوم",
        "grade": "الصف الثاني الإعدادي",
        "units": [
            {
                "unitId": "u01",
                "title": "المادة والحرارة",
                "chapters": [
                    {
                        "chapterId": "ch01",
                        "title": "حالات المادة",
                        "skills": [
                            {
                                "skillId": "sci-p2-u1-s1",
                                "title": "المقارنة بين حركة جزيئات الصلب والسائل والغاز",
                                "chapterId": "ch01",
                                "beatId": "lab",
                                "difficultyRange": ["L1", "L2", "L3", "L4"],
                            }
                        ],
                    }
                ],
            }
        ],
    }
    valid_bank = {
        "questions": [
            {
                "id": "q-001",
                "skillId": "sci-p2-u1-s1",
                "difficulty": "L1",
                "type": "mcq",
                "timeLimitSec": 25,
                "status": "Draft",
                "stem": "أي حالات المادة لها شكل وحجم ثابتان؟",
                "options": ["الصلبة", "السائلة", "الغازية"],
                "answerIndex": 0,
                "remediation": "المادة الصلبة جزيئاتها متماسكة وتتحرك حركة اهتزازية في مواضعها.",
            },
            {
                "id": "q-002",
                "skillId": "sci-p2-u1-s1",
                "difficulty": "L2",
                "type": "tf",
                "timeLimitSec": 20,
                "status": "Reviewed",
                "stem": "المسافات البينية في الغازات أصغر من السوائل.",
                "answer": False,
                "remediation": "المسافات البينية في الغازات أكبر ما يمكن لأن قوى التماسك شبه منعدمة.",
            },
            {
                "id": "q-003",
                "skillId": "sci-p2-u1-s1",
                "difficulty": "L3",
                "type": "fill",
                "timeLimitSec": 35,
                "status": "Approved",
                "stem": "تتحرك جزيئات المادة الصلبة حركة ____ حول مواضع سكونها.",
                "answer": "اهتزازية",
                "remediation": "بسبب قوة التماسك الكبيرة تقتصر حركة الجزيئات على الاهتزاز في مكانها.",
            },
        ]
    }
    valid_gens = {
        "generators": [
            {
                "generatorId": "gen-heat-q",
                "skillId": "sci-p2-u1-s1",
                "difficulty": "L3",
                "templateAr": "احسب كمية الحرارة اللازمة لتسخين {m} كجم من مادة حرارتها النوعية {c} جول/كجم.°م بمقدار {dt} °م.",
                "variables": {"m": [1, 2, 5], "c": [400, 900, 4186], "dt": [10, 20, 30]},
                "formula": "m * c * dt",
                "unit": "جول",
                "stepsAr": "نطبق القانون Q = m × c × ΔT = {m} × {c} × {dt}",
            }
        ]
    }

    errs, warns, stats = validate_pack_data(valid_tree, [("u01.bank.json", valid_bank)], valid_gens)
    assert not errs, f"Expected valid self-test sample to pass, got errors: {errs}"
    assert not warns, f"Expected no warnings on valid self-test sample, got: {warns}"
    assert stats["questions"] == 3 and stats["generators"] == 1

    # Intentionally broken sample (missing skill ref, duplicate mcq option, invalid timer, invalid status)
    broken_bank = {
        "questions": [
            {
                "id": "bad-001",
                "skillId": "does-not-exist",
                "difficulty": "L9",
                "type": "mcq",
                "timeLimitSec": 5,
                "status": "Pending",
                "stem": "سؤال غير مكتمل",
                "options": ["أ", "أ", "ب"],
                "answerIndex": 5,
                "remediation": "",
            }
        ]
    }
    berrs, _, _ = validate_pack_data(valid_tree, [("bad.bank.json", broken_bank)], None)
    assert len(berrs) >= 6, f"Expected linter to catch multiple errors in broken sample, got: {berrs}"

    print(f"SELF_TEST_PASSED (valid: 0 errors, 0 warnings; broken caught {len(berrs)} errors)")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Validate a Noor Arena curriculum pack (noor-pack/)")
    ap.add_argument("--pack-dir", default="", help="Path to books/<slug>/noor-pack")
    ap.add_argument("--self-test", action="store_true", help="Run built-in linter self-test")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()

    if not args.pack_dir:
        ap.error("--pack-dir is required unless --self-test is set")

    pdir = pathlib.Path(args.pack_dir)
    if not pdir.is_dir():
        print(f"ERROR: pack directory not found: {pdir}", file=sys.stderr)
        return 1

    tree_path = pdir / "skills-tree.json"
    if not tree_path.exists():
        print(f"ERROR: missing {tree_path}", file=sys.stderr)
        return 1

    skills_tree = json.loads(tree_path.read_text(encoding="utf-8"))
    bank_paths = sorted(set(list(pdir.glob("*.bank.json")) + ([pdir / "bank.json"] if (pdir / "bank.json").exists() else [])))
    if not bank_paths:
        print(f"ERROR: no *.bank.json or bank.json found in {pdir}", file=sys.stderr)
        return 1

    banks = [(bp.name, json.loads(bp.read_text(encoding="utf-8"))) for bp in bank_paths]
    gen_path = pdir / "generators.json"
    generators = json.loads(gen_path.read_text(encoding="utf-8")) if gen_path.exists() else None

    errors, warnings, stats = validate_pack_data(skills_tree, banks, generators)
    print(f"Noor Pack Summary: {stats['skills']} skills, {stats['questions']} questions ({stats['banks']} bank file(s)), {stats['generators']} generators")
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)

    if errors:
        print(f"VALIDATION_FAILED: {len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1

    print(f"NOOR_PACK_VALID: 0 errors, {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
