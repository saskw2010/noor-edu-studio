---
name: noor-edu-studio
description: Companion workflow for Papermorph to build or upgrade Arabic RTL K-12 interactive web books to the v2.0 mobile-responsive, printable study-sheet, bottom lab dock, and dual-voice (Salma/Hamed) standard, validate them end-to-end with Playwright, publish to GitHub Pages, and export/lint IXL-style Noor Arena curriculum packs (`noor-pack/`: skills tree, L1-L4 question banks, parametric generators, and `noor-bridge.js`). استخدم هذه المهارة لبناء أو ترقية الكتب العربية التفاعلية بمستوى الموبايل والصوتين، أو لتوليد وفحص بنوك الأسئلة وشجرة المهارات لمنصة نور.
---

# Noor Edu Studio

هذه المهارة **مرافقة لـ `papermorph`** ولا تعدّل ملفات `papermorph` الأصلية أبداً. استخدمها جنباً إلى جنب مع `C:\Users\mosta\.agents\skills\papermorph\SKILL.md` لكل مشروع تعليمي عربي K-12 أو ربط مع منصة **نور (`Noor Arena`)**.

## متى تقرأ أي مرجع؟

| الهدف | المرجع |
|---|---|
| هيكلة الدروس العربية (`~9` دقائق، `lab`، `why_apply`، 6 أسئلة `final1`)، واجهات `BOOK_STUDY` و`labAsk`، وقواعد RTL/Bidi | [references/arabic-v2-standard.md](references/arabic-v2-standard.md) |
| قواعد التجاوب على الموبايل (`390×844` و`844×390`)، المختبر السفلي `.lab-card-mobile`، وإصلاح `file://` للصوتين | [references/mobile-rtl-checklist.md](references/mobile-rtl-checklist.md) |
| عقد موديول `Noor Arena` المنفصل، Schema `Arena.*`، صيغ `noor-pack/`، وأحداث `noor-bridge.js` | [references/noor-arena-contract.md](references/noor-arena-contract.md) |
| الوحدات المرافقة `v1.3.0`: مركز التقييمات (`assessments/` أ/ب/ج + خطة المذاكرة)، استيكرات ليلة الامتحان (`stickers/`)، الخرائط الذهنية التفاعلية (`mindmaps/`)، ومكافحة تحيّز الاختيار الأول | [references/companion-modules.md](references/companion-modules.md) |

## القوالب الجاهزة (`templates/`)

انسخها إلى `site/<slug>/lib/`:

- [templates/study-kit.js](templates/study-kit.js) — `window.BOOK_STUDY` (مع اسم بديل `window.SCI_STUDY`): نافذة الملخص 4 تبويبات قابلة للطباعة + Bottom Sheet على الموبايل + `labAsk` بـ Portrait Dock + شريط الوضع الأفقي.
- [templates/voice-picker.js](templates/voice-picker.js) — منتقي الصوتين الافتراضيين (`ar`: سلمى / `ar-m`: حامد) مع تعطيل `AudioContext` على `file://` لمنع كتم CORS، ومفتاح تخزين تلقائي `${slug}:voice`.
- [templates/book-v2-responsive.css](templates/book-v2-responsive.css) — طبقة التنسيق العربي RTL والتجاوب الكامل للموبايل و`@media print` (تُضاف لـ `lib/book.css`).
- [templates/noor-bridge.js](templates/noor-bridge.js) — جسر الربط الاختياري مع **Noor Arena**: يعمل بصمت عند فتح الكتاب منفرداً، ويدعم `?beat=<beatId>` للرابط العلاجي، وAnti-AFK، وزر **`🏆 ابدأ تحدي الدرس في نور`**.
- [templates/mindmap-kit.js](templates/mindmap-kit.js) و[templates/mindmap-kit.css](templates/mindmap-kit.css) — محرّك الخرائط الذهنية التفاعلي (`window.NOOR_MINDMAP`) بدون أي مكتبات خارجية: خريطة المنهج + خريطة لكل وحدة + وضع التسميع + بحث + عرض شجرة + طباعة A4 أفقي + تنزيل SVG/PNG (يدعم `RTL` و`LTR`).

## السكريبتات (`scripts/`)

| السكريبت | الغرض |
|---|---|
| [scripts/synth_dual_voices.ps1](scripts/synth_dual_voices.ps1) | توليد صوتي سلمى وحامد **بالتتابع** مع إعادة المحاولة الآلية ضد انقطاع Edge TTS |
| [scripts/verify_book_v2.py](scripts/verify_book_v2.py) | فحص Playwright شامل: Desktop `1600×960` + Mobile Portrait `390×844` + Landscape `844×390` + اختبار `file://` CORS |
| [scripts/validate_noor_pack.py](scripts/validate_noor_pack.py) | Auto-Linter لفحص `skills-tree.json` وبنوك `*.bank.json` و`generators.json` وتغطية `L3/L4` |
| [scripts/publish_gh_pages.ps1](scripts/publish_gh_pages.ps1) | نشر مجلد `site/` إلى فرع `gh-pages` عبر `git subtree split` (دون الحاجة لصلاحية `workflow`) |
| [scripts/build_mindmaps.py](scripts/build_mindmaps.py) | توليد صفحة الخرائط الذهنية التفاعلية (`site/<slug>/mindmaps/`) للمنهج ولكل وحدة تلقائياً من ملخصات الدروس والاستيكرات |

---

## سير العمل (Workflows)

### Workflow A — بناء كتاب عربي تفاعلي جديد بمستوى v2.0
1. ابدأ مشروع الكتاب باستخدام `papermorph` (`new_book.py` و`outline.py` و`split_pages.py`) واملأ `style.json`.
2. انسخ قوالب `templates/` إلى `site/<slug>/lib/`.
3. في صفحات `chNN/index.html`:
   - ضع `data-book-slug="<slug>"` على `<html>`.
   - حمّل `voice-picker.js` **قبل** `engine.js`.
   - حمّل `study-kit.js` و`noor-bridge.js` **بعد** `engine.js`.
4. ابنِ كل درس وفق [references/arabic-v2-standard.md](references/arabic-v2-standard.md) (`lab` + `why_apply` + 6 أسئلة `final1` + `BOOK_STUDY.register(...)`).
5. ولّد الصوتين بالتتابع:
   ```powershell
   & "$env:USERPROFILE\.gemini\config\plugins\noor-edu-studio\skills\noor-edu-studio\scripts\synth_dual_voices.ps1" -BookRoot "e:\antigravity_workspace\papermorph-books" -Slug "<slug>"
   ```
6. ولّد الخرائط الذهنية التفاعلية للمنهج والوحدات:
   ```powershell
   $env:PYTHONIOENCODING = 'utf-8'
   python "$env:USERPROFILE\.gemini\config\plugins\noor-edu-studio\skills\noor-edu-studio\scripts\build_mindmaps.py" --site-dir "e:\antigravity_workspace\papermorph-books\site\<slug>"
   ```

### Workflow B — ترقية كتاب Papermorph قائم إلى v2.0
1. استبدل/أضف `study-kit.js`، `voice-picker.js`، وقواعد `book-v2-responsive.css` مع الإبقاء على متغيرات ألوان الكتاب.
2. أضف `BOOK_STUDY.register(...)` ومقطع `lab` التفاعلي وتأكد من عزل وحدات القياس/الأرقام بـ `\u2066...\u2069`.
3. شغّل `scripts/build_mindmaps.py` لإضافة `mindmaps/` واربط زر `🧠 خرائط ذهنية` في الغلاف والمكتبة.
4. شغّل Workflow D للتحقق من الديسكتوب والموبايل والصوتين والخرائط الذهنية.

### Workflow C — تصدير وفحص حزمة `noor-pack/` لمنصة Noor Arena
1. أنشئ المجلد الخاص `books/<slug>/noor-pack/` (خارج `site/`).
2. أضف `skills-tree.json`، وملفات `uNN.bank.json` (25–40 سؤالاً/وحدة موزّعة على `L1..L4` مع `remediation` لكل سؤال)، و`generators.json` للمسائل الرقمية المتغيرة وفق [references/noor-arena-contract.md](references/noor-arena-contract.md).
3. افحص الحزمة:
   ```powershell
   python "$env:USERPROFILE\.gemini\config\plugins\noor-edu-studio\skills\noor-edu-studio\scripts\validate_noor_pack.py" --pack-dir "books\<slug>\noor-pack"
   ```
4. اربط الدروس في `Noor Arena` برابط علاجي `?beat=<beatId>` بحيث يفتح للطالب نفس المشهد عند الخطأ، واجعل **التصحيح والعدّاد الزمني على السيرفر فقط**.

### Workflow D — التحقق الشامل والنشر إلى GitHub Pages
1. تأكد أن خادم المعاينة المحلي يعمل (`serve.py 8765 site`), ثم شغّل الفحص:
   ```powershell
   $env:CHROME = 'C:\Users\mosta\AppData\Local\ms-playwright\chromium-1234\chrome-win64\chrome.exe'
   uv run --with playwright python "$env:USERPROFILE\.gemini\config\plugins\noor-edu-studio\skills\noor-edu-studio\scripts\verify_book_v2.py" --base-url "http://127.0.0.1:8765/<slug>" --site-dir "e:\antigravity_workspace\papermorph-books\site\<slug>"
   ```
2. بعد عمل `git commit` للنسخة المختبرة (مع بقاء `*.pdf` و`pages/` و`review/` خارج Git):
   ```powershell
   & "$env:USERPROFILE\.gemini\config\plugins\noor-edu-studio\skills\noor-edu-studio\scripts\publish_gh_pages.ps1" -RepoPath "e:\antigravity_workspace\papermorph-books"
   ```
