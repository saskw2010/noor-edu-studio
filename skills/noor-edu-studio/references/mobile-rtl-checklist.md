# قائمة التحقق للموبايل وRTL والصوت المزدوج (Mobile & Voice Checklist)

هذا المرجع يجمع كل الإصلاحات المثبتة في `science-prep2-t1` v2.0.0 لمنع رجوع أي عيوب على الموبايل أو أثناء التشغيل بدون سيرفر.

## 1. مقاسات القبول الأساسية

| المقاس | الشرط الإلزامي |
|---|---|
| **Desktop (`1600×960`)** | صفر أخطاء Console/Page؛ `.card.band.lab-host { display: block !important; }` بعرض كامل أسفل المسرح |
| **Mobile Portrait (`390×844`)** | `scrollWidth - innerWidth <= 2` في الغلاف والفهرس؛ شريط `#bar` من سطرين؛ المختبر التفاعلي كـ Dock سفلي أصلي `.lab-card-mobile`؛ نافذة الملخص كـ Bottom Sheet (`92dvh`) |
| **Mobile Landscape (`844×390`)** | المختبر يعود تلقائياً لبطاقة `.lab-card` داخل `BAND` دون Overflow أو قصّ |

## 2. قواعد `study-kit.js` + `book-v2-responsive.css`

- **الزر داخل `#bar`**: يجب ضبط `btn.dir = 'rtl'` واستخدام `<span class="m-hide"> وقوانين</span>` ليظهر النص مضبوطاً ومختصراً (`📘 ملخص`) على شاشات `<=700px`.
- **شريط `#bar` ذو السطرين**: عند `max-width: 700px` يأخذ `.segs` القاعدة `flex: 1 0 100%; order: 10;` ليبقى شريط التقدّم مريحاً للمس.
- **إعادة الإرساء (Re-docking) للمختبر**: عند `innerWidth <= 760 && innerHeight > innerWidth` يُركَّب `.lab-card-mobile` مباشرة على `document.body` ويُضاف `body.mobile-lab-open` لرفع `#frame` إلى `top: 24%`. عند تدوير الشاشة يعود فوراً إلى `card(BAND, 'lab-host')`، ويُنظَّف كل ذلك داخل `P.cleanup`.
- **شريط التوجيه للوضع الأفقي**: `📱 وضع أفقي كامل` يظهر فقط على Portrait `<=760px` ويُحفظ إغلاقه في `sessionStorage` تحت `${slug}:hide-rot` ويختفي أثناء `mobile-lab-open` أو ملء الشاشة.

## 3. الصوت المزدوج (سلمى + حامد) والتشغيل عبر `file://`

- **الأصوات الافتراضية**:
  - `ar`: `ar-EG-SalmaNeural` (سلمى 👩)
  - `ar-m`: `ar-SA-HamedNeural` (حامد 👨)
- **التوليد الآمن**: استخدم `scripts/synth_dual_voices.ps1` **بالتتابع** (وليس بالتوازي) مع إعادة المحاولة لتجنب انقطاعات Edge TTS العابرة (`IncompleteAudio` / `close code 1006`).
- **إصلاح `file://` CORS**: يجب تحميل `templates/voice-picker.js` **قبل** `engine.js` في صفحات الدروس. الملف يعطّل `AudioContext` على `location.protocol === 'file:'` فقط حتى يعمل عنصر `<audio>` الأصلي بصوت كامل بدون كتم صامت.
- **التحقق الآلي**: شغّل `scripts/verify_book_v2.py` مع `--site-dir` لتأكيد أن `SND.vctx === null` على `file://` وأن كلا الصوتين يعملان ويتبدّلان بنجاح.

## 4. فخاخ متكررة تم حلها

- في `book.css` الافتراضي قد ترث `.card.band.lab-host` قاعدة `display: grid` فتحرك البطاقة لليمين — احتفظ دائماً بـ `:root .card.band.lab-host { display: block !important; }`.
- في اختبارات Playwright لا تنقر `.lab-pill` النشط بالفعل؛ استخدم `.lab-pill:not(.is-active)`.
- عند استدعاء `seek(idx, false)` في Papermorph، يتولى `engine.js` فتح الـ `ask` تلقائياً — لا تستدعِ `ask()` يدوياً مرة ثانية وإلا ستظهر بطاقتان.
