# عقد موديول Noor Arena المستقل (IXL-Style Mastery & Competitions)

**المبدأ المعماري:** يبقى كتاب `Papermorph` طبقة شرح تفاعلية صافية وسريعة، ويعمل **`Noor Arena`** كـ **موديول مستقل (Bounded Context)** لا يلمس جداول «نور» الأساسية، بل يرتبط بـ **4 نقاط عقد فقط (`Minimal Contract`)**.

---

## 1. عقد الربط المصغّر مع «نور / Sky365Offers» (4 كيانات فقط)

| الكيان | المصدر (Read / Auth) | الحقول الأساسية |
|---|---|---|
| **التسجيل والهوية (`Auth / Users`)** | SSO / JWT من نور أو تسجيل عام B2C | `UserId`, `TenantId`, `DisplayName`, `Roles` |
| **بيانات الطالب (`Students`)** | API / View قراءة فقط | `StudentId`, `GradeId`, `ClassId`, `SchoolId?` |
| **بيانات المدرسين وتقييمهم (`Teachers`)** | API / View قراءة فقط | `TeacherId`, `SubjectIds[]`, `EvaluationScore`, `CanApproveBank` |
| **المواد والصفوف (`Subjects & Grades`)** | API / View قراءة فقط | `SubjectId`, `GradeId`, `TermId` |

## 2. Schema مستقل في SQL Server (`Arena.*`)

متوافق مع قاعدة Domain Schema Ownership في `Sky365Offers`:

- `Arena.SkillTree`: شجرة المهارات بأسلوب IXL (`SkillId`, `SubjectId`, `GradeId`, `BookSlug`, `ChapterId`, `BeatId`, `ParentSkillId`, `TitleAr`, `DifficultyRange`).
- `Arena.QuestionBank`: الأسئلة (`QuestionId`, `SkillId`, `Difficulty L1..L4`, `Type`, `StemAr`, `OptionsJson`, `AnswerPayloadServerOnly`, `RemediationAr`, `TimeLimitSec`, `Status Draft|Reviewed|Approved`).
- `Arena.QuestionGenerators`: قوالب المولّدات الحسابية المتغيرة (`GeneratorId`, `SkillId`, `TemplateAr`, `VariablesJson`, `Formula`, `Unit`, `StepsTemplateAr`).
- `Arena.TeacherApprovals`: سجل اعتماد المدرسين (`ApprovalId`, `QuestionId`, `TeacherId`, `Decision`, `ReviewedAt`) — **تُحتسب جودة الاعتماد ضمن مؤشر تقييم المدرس**.
- `Arena.StudentSkillMastery`: تتبّع **SmartScore (0 → 100)** لكل طالب في كل مهارة + `BestStreak` + `LastPracticedAt`.
- `Arena.Competitions`: إعدادات المسابقات والجوائز (`CompetitionId`, `Scope`, `StartsAt`, `EndsAt`, `LiveFinalRequired`).
- `Arena.AttemptSessions`: جلسات التدريب/المسابقة بالبذرة العشوائية (`Seed`), التوقيت المصدَّق من السيرفر، والنقاط.
- `Arena.Leaderboards`: لوحات الصدارة اليومية/الأسبوعية/الموسمية.

> **قاعدة أمنية إلزامية:** في المسابقات والتحديات، يتم **سحب الأسئلة، توليد أرقام المولّدات (`Seed`)، احتساب الزمن، والتصحيح على السيرفر فقط**. لا تُرسل الإجابة الصحيحة أبداً إلى المتصفح قبل تسليم الإجابة.

---

## 3. خط الإنتاج الهجين بدون إدخال يدوي (Zero-Manual-Typing Pipeline)

1. **المولّدات البرمجية (`generators.json`)**: للمسائل الرقمية والقوانين والتحويلات — قالب واحد يولّد مئات الأسئلة بأرقام مختلفة لكل طالب لمنع تسريب الإجابات.
2. **التوليد الآلي من نفس PDF المنهج**: أثناء بناء الكتاب التفاعلي يُصدَّر `noor-pack/` بـ 25–40 سؤالاً لكل وحدة موزّعة على `L1` (تذكّر)، `L2` (فهم)، `L3` (تطبيق/علّل)، `L4` (تحدي الأبطال).
3. **الفاحص الآلي (`scripts/validate_noor_pack.py`)**: يتحقق من التكرار، سلامة المهارات، وجود `remediation` لكل سؤال، والتغطية.
4. **مراجعة المدرس السريعة (`Draft → Reviewed → Approved`)**: اعتماد 100 سؤال في دقائق بدل كتابتها يدوياً.

---

## 4. عقود JSON داخل `books/<slug>/noor-pack/`

### `skills-tree.json`
```json
{
  "bookSlug": "science-prep2-t1",
  "subject": "العلوم",
  "grade": "الصف الثاني الإعدادي",
  "units": [
    {
      "unitId": "u01",
      "title": "المادة والطاقة الحرارية",
      "chapters": [
        {
          "chapterId": "ch01",
          "title": "حالات المادة",
          "skills": [
            {
              "skillId": "sci-p2-u1-c1-s1",
              "title": "التمييز بين حركة جزيئات الصلب والسائل والغاز",
              "chapterId": "ch01",
              "beatId": "lab",
              "difficultyRange": ["L1", "L2", "L3", "L4"]
            }
          ]
        }
      ]
    }
  ]
}
```

### `u01.bank.json` (أو `bank.json`)
```json
{
  "questions": [
    {
      "id": "sci-u1-001",
      "skillId": "sci-p2-u1-c1-s1",
      "difficulty": "L1",
      "type": "mcq",
      "timeLimitSec": 25,
      "status": "Draft",
      "stem": "أي حالات المادة لها شكل وحجم ثابتان؟",
      "options": ["الصلبة", "السائلة", "الغازية"],
      "answerIndex": 0,
      "remediation": "قوى التماسك في الصلبة أكبر ما يمكن فتتحرك الجزيئات حركة اهتزازية في مواضعها.",
      "sourcePage": 4
    }
  ]
}
```

### `generators.json` (اختياري للأسئلة المتغيرة)
```json
{
  "generators": [
    {
      "generatorId": "gen-specific-heat-q",
      "skillId": "sci-p2-u1-c3-s1",
      "difficulty": "L3",
      "templateAr": "احسب كمية الحرارة اللازمة لتسخين {m} كجم من مادة حرارتها النوعية {c} جول/كجم.°م بمقدار {dt} °م.",
      "variables": { "m": [1, 2, 5], "c": [400, 900, 4186], "dt": [10, 20, 30] },
      "formula": "m * c * dt",
      "unit": "جول",
      "stepsAr": "نطبق Q = m × c × ΔT = {m} × {c} × {dt}"
    }
  ]
}
```

---

## 5. الربط الحي عبر `templates/noor-bridge.js`

- **الرابط العلاجي من IXL إلى Papermorph (Deep-Link)**:
  عندما يخطئ الطالب في مهارة داخل `Noor Arena`، يفتح الرابط:
  `site/<bookSlug>/<chapterId>/?beat=<beatId>&noorToken=...`
  فيقوم `noor-bridge.js` تلقائياً بإخفاء الغلاف والقفز إلى نفس المشهد/المعمل بالضبط.
- **الأحداث المرسلة إلى نور (مع حماية Anti-AFK)**:
  - `LESSON_STARTED`
  - `BEAT_WATCHED` (`beatId`, `activeSeconds`)
  - `QUICK_CHECK_RESULT` (`itemId`, `right`, `total`)
  - `LESSON_COMPLETED` (`watchedBeats`, `totalBeats`, `activeSeconds`)
- **زر التحدي في شاشة النهاية**: يحقن `noor-bridge.js` زر **`🏆 ابدأ تحدي الدرس في نور`** تلقائياً عند توفر `challengeUrl` أو عند فتح الكتاب داخل `iframe` لمنصة نور.
