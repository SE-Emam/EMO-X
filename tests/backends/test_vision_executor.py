"""Tests for the real vision executor (gate + oracles + hashes)."""

import importlib.util
import json
import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
for _p in (_ROOT, os.path.join(_ROOT, "shared")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, path
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


VIS = os.path.join(_ROOT, "suites", "vision")
EXEC = _load("vis_executor_tests", os.path.join(VIS, "executor.py"))


def _no_image_chat(messages, **kw):
    raise RuntimeError("unsupported content: image_url parts rejected")


def _vision_chat_factory(reply_text):
    def chat(messages, **kw):
        parts = (messages or [{}])[0].get("content", [])
        assert any(isinstance(p, dict) and p.get("type") == "image_url" for p in parts), (
            "vision message must carry an image part"
        )
        return reply_text, 0.5, {}

    return chat


class VisionGateTests(unittest.TestCase):
    def test_gate_failure_is_void_not_fail(self):
        rec, resp = EXEC.run_family(
            "V1", _no_image_chat, run_id="R", model_id="m", trial_id=1, base_url=""
        )
        self.assertEqual(rec["primary_status"], "VOID")
        self.assertFalse(rec["eligible_for_task_score"])
        self.assertIn("vision-gate", rec.get("error", ""))
        self.assertTrue(resp.get("void"))

    def test_bad_variant_raises(self):
        with self.assertRaises(TypeError):
            EXEC.run_family(
                "V1",
                _no_image_chat,
                run_id="R",
                model_id="m",
                trial_id=1,
                variant="novel",
                base_url="",
                force=True,
            )

    def test_unknown_family_raises(self):
        with self.assertRaises(KeyError):
            EXEC.run_family(
                "V99", _no_image_chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
            )


class VisionHintSSRFTests(unittest.TestCase):
    def test_hint_rejects_metadata_without_request(self):
        vb = _load("vision_bench_run_vision", os.path.join(_ROOT, "vision-bench", "run_vision.py"))
        self.assertIsNone(vb.models_hint_supports_vision("http://169.254.169.254/"))

    def test_hint_rejects_loopback_without_request(self):
        vb = _load("vision_bench_run_vision", os.path.join(_ROOT, "vision-bench", "run_vision.py"))
        self.assertIsNone(vb.models_hint_supports_vision("http://localhost:11434/"))


class VisionOracleTests(unittest.TestCase):
    def test_count_pass(self):
        chat = _vision_chat_factory("7")
        rec, _ = EXEC.run_family(
            "V4", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "PASS")
        self.assertEqual(rec["score"], 1.0)

    def test_count_fail(self):
        chat = _vision_chat_factory("5")
        rec, _ = EXEC.run_family(
            "V4", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "FAIL")

    def test_arabic_keywords(self):
        chat = _vision_chat_factory("تسجيل الدخول مرحبا بك في المتجر زر الدخول أحمر")
        rec, _ = EXEC.run_family(
            "V3", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "PASS")

    def test_arabic_partial_keywords_fail(self):
        # Sprint 1: V3 now requires 6 keywords; 2/6 must FAIL.
        chat = _vision_chat_factory("تسجيل الدخول مرحبا")
        rec, _ = EXEC.run_family(
            "V3", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "FAIL")

    def test_arabic_normalized_match(self):
        # Normalized alef (أحمر with hamza) matches despite variant form.
        chat = _vision_chat_factory("تسجيل الدخول مرحبا بك في المتجر زر الدخول احمر")
        rec, _ = EXEC.run_family(
            "V3", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "PASS")

    def test_arabic_card_2_oracle(self):
        fixtures_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "vision-bench",
            "fixtures",
        )
        self.assertTrue(os.path.isfile(os.path.join(fixtures_dir, "arabic_card_2.png")))
        with open(os.path.join(fixtures_dir, "ground_truth.json"), "r", encoding="utf-8") as f:
            gt = json.load(f)
        entry = gt["arabic_card_2.png"]
        keywords = entry["keywords"]
        self.assertEqual(len(keywords), 6)

        import scoring

        norm_reply = scoring.normalize_arabic("إعدادات الحساب حفظ التغييرات الآن زر الحفظ أزرق")
        self.assertTrue(all(scoring.normalize_arabic(kw) in norm_reply for kw in keywords))

        norm_variant = scoring.normalize_arabic("اعدادات الحساب حفظ التغييرات الان زر الحفظ ازرق")
        self.assertTrue(all(scoring.normalize_arabic(kw) in norm_variant for kw in keywords))

        norm_partial = scoring.normalize_arabic("إعدادات الحساب")
        self.assertFalse(all(scoring.normalize_arabic(kw) in norm_partial for kw in keywords))

    def test_conjunctive_count_pass(self):
        chat = _vision_chat_factory("There are 4 red squares.")
        rec, _ = EXEC.run_family(
            "V6", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "PASS")

    def test_conjunctive_count_rejects_single_attribute(self):
        # "7" is the V4 (blue circles) answer: conjunction must fail it.
        chat = _vision_chat_factory("7")
        rec, _ = EXEC.run_family(
            "V6", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "FAIL")

    def test_count_word_form_pass(self):
        # Sprint 1: normalize_int accepts English words.
        chat = _vision_chat_factory("seven")
        rec, _ = EXEC.run_family(
            "V4", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "PASS")

    def test_count_arabic_indic_pass(self):
        # Sprint 1: Arabic-Indic digits accepted.
        chat = _vision_chat_factory("٧")
        rec, _ = EXEC.run_family(
            "V4", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "PASS")

    def test_count_off_by_one_fingerprint(self):
        # Sprint 1: 6 vs 7 logs WRONG_RESULT (off_by_1), still FAIL/0.0.
        chat = _vision_chat_factory("6")
        rec, _ = EXEC.run_family(
            "V4", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "FAIL")
        self.assertEqual(rec.get("primary_failure"), "WRONG_RESULT (off_by_1)")

    def test_count_invalid_no_int(self):
        # Sprint 1: no parseable number -> INVALID (not FAIL).
        chat = _vision_chat_factory("I cannot see clearly")
        rec, _ = EXEC.run_family(
            "V4", chat, run_id="R", model_id="m", trial_id=1, base_url="", force=True
        )
        self.assertEqual(rec["primary_status"], "INVALID")
        self.assertEqual(rec.get("primary_failure"), "INVALID_NO_INT")

    def test_exact_dispatch_map(self):
        # Sprint 1: FAMILY_TEST_MAP covers all families deterministically.
        self.assertEqual(set(EXEC.FAMILY_TEST_MAP.keys()), set(EXEC.FAMILY_IDS))
        for fam, tname in EXEC.FAMILY_TEST_MAP.items():
            self.assertTrue(tname.startswith(fam + "_"), (fam, tname))

    def test_perturbed_variant_v4(self):
        # Sprint 1: V4 perturbed routes to same count oracle (7).
        chat = _vision_chat_factory("7")
        rec, resp = EXEC.run_family(
            "V4",
            chat,
            run_id="R",
            model_id="m",
            trial_id=1,
            base_url="",
            force=True,
            variant="perturbed",
        )
        self.assertEqual(rec["primary_status"], "PASS")
        self.assertEqual(rec["variant_class"], "perturbed")
        self.assertIn("perturbed", rec["instance_id"])

    def test_perturbed_variant_v5(self):
        # Sprint 1: V5 perturbed routes to same count oracle (3).
        chat = _vision_chat_factory("3")
        rec, _ = EXEC.run_family(
            "V5",
            chat,
            run_id="R",
            model_id="m",
            trial_id=1,
            base_url="",
            force=True,
            variant="perturbed",
        )
        self.assertEqual(rec["primary_status"], "PASS")
        self.assertEqual(rec["variant_class"], "perturbed")

    def test_perturbed_rejected_for_grounding(self):
        # Sprint 1: perturbed only valid for V4/V5.
        chat = _vision_chat_factory("7")
        with self.assertRaises(TypeError):
            EXEC.run_family(
                "V1",
                chat,
                run_id="R",
                model_id="m",
                trial_id=1,
                base_url="",
                force=True,
                variant="perturbed",
            )

    def test_hashes_stable(self):
        h1, h2 = EXEC.prompt_pack_sha256(), EXEC.prompt_pack_sha256()
        self.assertEqual(h1, h2)
        self.assertEqual(len(h1), 64)
        hh = EXEC.harness_sha256()
        self.assertEqual(len(hh), 64)

    def test_v1_v2_exact_ground_truth_boxes_pass(self):
        for family, box in (
            ("V1", {"x_min": 175, "y_min": 633, "x_max": 425, "y_max": 717}),
            ("V2", {"x_min": 75, "y_min": 87, "x_max": 225, "y_max": 163}),
        ):
            with self.subTest(family=family):
                chat = _vision_chat_factory(json.dumps(box))
                rec, _ = EXEC.run_family(
                    family,
                    chat,
                    run_id="ground-truth",
                    model_id="fixture",
                    trial_id=1,
                    base_url="",
                    force=True,
                )
                self.assertEqual(rec["primary_status"], "PASS")
                self.assertEqual(rec["score"], 1.0)

    def test_v1_wrong_grounding_box_is_model_failure(self):
        chat = _vision_chat_factory('{"x_min": 0, "y_min": 0, "x_max": 100, "y_max": 100}')
        rec, _ = EXEC.run_family(
            "V1",
            chat,
            run_id="wrong-grounding",
            model_id="fixture",
            trial_id=1,
            base_url="",
            force=True,
        )
        self.assertEqual(rec["primary_status"], "FAIL")
        self.assertEqual(rec["primary_failure"], "WRONG_RESULT")

    def test_forced_provider_failure_is_error_not_model_failure(self):
        def chat(*_args, **_kwargs):
            raise RuntimeError("provider timeout")

        rec, response = EXEC.run_family(
            "V1",
            chat,
            run_id="provider-error",
            model_id="fixture",
            trial_id=1,
            base_url="",
            force=True,
        )
        self.assertEqual(rec["primary_status"], "ERROR")
        self.assertEqual(rec["primary_failure"], "BACKEND_ERROR")
        self.assertFalse(rec["eligible_for_task_score"])
        self.assertFalse(rec["eligible_for_pass_rate"])
        self.assertIn("provider timeout", response["error"])

    def test_forced_unsupported_image_is_error_not_model_failure(self):
        rec, response = EXEC.run_family(
            "V1",
            _no_image_chat,
            run_id="unsupported-image",
            model_id="fixture",
            trial_id=1,
            base_url="",
            force=True,
        )
        self.assertEqual(rec["primary_status"], "ERROR")
        self.assertEqual(rec["primary_failure"], "BACKEND_ERROR")
        self.assertFalse(rec["eligible_for_task_score"])
        self.assertFalse(rec["eligible_for_pass_rate"])
        self.assertIn("unsupported", response["error"])


if __name__ == "__main__":
    unittest.main()
