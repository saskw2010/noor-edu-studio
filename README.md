# Noor Edu Studio

**إضافة مرافقة (Companion Plugin) لمهارة `papermorph` لبناء المناهج العربية التفاعلية بمستوى `v2.0` وتصدير حزم `Noor Arena` التكيّفية (بأسلوب IXL).**

This plugin extends — without modifying — the upstream `papermorph` skill so updates to `papermorph` never overwrite Sky365 / Noor customizations.

---

## ماذا تتضمن الإضافة؟ | What's Included

| النوع | الملف / المسار | الوظيفة |
|---|---|---|
| **Skill** | `skills/noor-edu-studio/SKILL.md` | دليل التشغيل الكامل لبناء الكتب العربية v2.0، الترقية للموبايل والصوتين، تصدير `noor-pack/`، والتحقق والنشر |
| **Rule** | `rules/AGENTS.md` | قواعد دائمة تحمي مهارة `papermorph` الأصلية، تمنع تتبع ملفات PDF، وتفرض التصحيح على السيرفر لمسابقات نور |
| **Templates (4)** | `skills/noor-edu-studio/templates/` | `study-kit.js`, `voice-picker.js`, `book-v2-responsive.css`, `noor-bridge.js` |
| **Scripts (4)** | `skills/noor-edu-studio/scripts/` | `synth_dual_voices.ps1`, `verify_book_v2.py`, `validate_noor_pack.py`, `publish_gh_pages.ps1` |
| **References (3)** | `skills/noor-edu-studio/references/` | `arabic-v2-standard.md`, `mobile-rtl-checklist.md`, `noor-arena-contract.md` |

## التكامل مع `papermorph`

- استخدم **`papermorph`** لمحرك الدروس والأنيميشن (`engine.js`, `tts.py`, `lint.py`, `check.py`).
- استخدم **`noor-edu-studio`** لإضافة:
  1. معيار الإثراء العربي (`~9` دقائق/درس + `lab` + `why_apply` + `final1` من 6 أسئلة).
  2. نافذة الملخص والقوانين (4 تبويبات قابلة للطباعة + Bottom Sheet على الموبايل).
  3. مختبر الموبايل السفلي الأصلي (`.lab-card-mobile` للوضع الطولي `390×844`).
  4. الصوتين العربيين (سلمى `ar-EG-SalmaNeural` + حامد `ar-SA-HamedNeural`) مع دعم التشغيل بدون سيرفر عبر `file://`.
  5. جسر الربط مع **Noor Arena** (`noor-bridge.js`) وحزمة `noor-pack/` (شجرة المهارات + بنك `L1–L4` + مولّدات IXL).
