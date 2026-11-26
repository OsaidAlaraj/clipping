# تدقيق مساحة C: (قراءة فقط، ما انحذف ولا انتقل شي)

C: حجمها 237.4 GB، فاضي 3.7 GB. L: فاضي 310 GB.
المقاسات تقريبية (جمع الملفات). مجموع اللي انقاس حوالي 165 GB من ~233 GB مستخدم؛ الباقي (~60 GB) غالبًا
`System Volume Information` (نقاط الاستعادة / shadow copies) وملفات ما بنقدر نقرأها بدون صلاحيات Admin.

## تحديث بعد قياس Admin
- نقاط الاستعادة صغيرة: 4.4 GB فقط (الحد الأقصى 4.75 GB)، فهي مش السبب.
- الفجوة اللي كنت قايلها انحلّت: `Program Files` فعليًا 51.3 GB (مش 27)، `Windows` 49.3 GB، `Program Files (x86)` 38 GB، `ProgramData` 16.5 GB، `Recovery` 2.6 GB (لا تلمسه)، و`Users` ~40 GB (ظهرت 0 لأنها junction في هذا الفحص).
- الخلاصة: السبب الأساسي برامج التطوير (Program Files بالنسختين = ~89 GB) ثم Windows نفسها. الكاشات وحدها ما بتكفي؛ أكبر مساحة قابلة للتحرير هي إزالة برامج مش مستعملة.

## الجدول

| البند | الحجم | آمن؟ | كيف | المساحة المتوقعة |
|---|---|---|---|---|
| نقاط الاستعادة / Shadow copies (غير مقاسة، تحتاج Admin) | ~قد يكون 30-60 GB | آمن إذا ما بدك رجوع للخلف | Admin: `vssadmin list shadowstorage` للقياس، ثم Disk Cleanup > Clean up system files > More Options > System Restore (يبقي آخر نقطة) | غير معروف لحد القياس |
| `AppData\Local\Temp` | 4.4 GB | آمن (الملفات المقفولة بتنتخطى) | Storage Sense / Disk Cleanup > Temporary files؛ وبعدها نوجّه TEMP/TMP على L: | ~4 GB |
| `Windows\SoftwareDistribution` (كاش التحديثات) | 1.0 GB | آمن | Disk Cleanup > Windows Update Cleanup | ~1 GB |
| `Windows\Installer` | 6.2 GB | لا تلمسه يدويًا | لا شي (ملفات MSI لازمة للإزالة/الإصلاح) | 0 |
| `WinSxS` | 16.9 GB | لا تلمسه يدويًا | فقط `DISM /Online /Cleanup-Image /StartComponentCleanup` (Admin) | ~1-3 GB |
| `Windows\assembly` (GAC) | 8.0 GB | لا | لا شي | 0 |
| `.copilot` | 4.4 GB | آمن غالبًا (كاش/جلسات Copilot) | احذف من التطبيق أو يدويًا بعد موافقتك | ≤4.4 GB |
| `AppData\Roaming\npm` (global packages) | 3.3 GB | حسب الحاجة | `npm ls -g` ثم `npm uninstall -g` للي ما بتستعمله | 1-3 GB |
| `AppData\Local\Android` | 3.6 GB | آمن إذا ما في تطوير أندرويد | Android Studio SDK Manager | ≤3.6 GB |
| `AppData\Local\NetBeans` | 3.3 GB | كاش، آمن إذا NetBeans مش مستعمل | حذف من التطبيق | ≤3.3 GB |
| `AppData\Local\Packages` | 3.2 GB | لا (تطبيقات Store) | Settings > Apps | قليل |
| `Downloads` | 2.8 GB | قرارك (ملفاتك) | انقلها لـ L: يدويًا | ≤2.8 GB |
| `.cache` | 2.3 GB | آمن (كاش، بيتنزّل ثاني) | نقل لـ L: بـ junction أو حذف | ≤2.3 GB |
| `ProgramData\Package Cache` | 2.1 GB | شبه آمن، لكن بيضر إصلاح برامج | لا أنصح | 0 |
| `AppData\Local\JetBrains` + `Roaming\JetBrains` | 1.5 GB | كاش آمن | File > Invalidate Caches | ~1 GB |
| `pnpm` + `pnpm-cache` + `npm-cache` + `pip` | ~1.5 GB | آمن (كاش) | `pnpm store prune`، `npm cache clean --force`، `pip cache purge` أو نقلها لـ L: | ~1.5 GB |
| `AppData\Roaming\Python` | 1.5 GB | حسب الحاجة | `pip list --user` | قليل |
| `Claude-Data` | 0.76 GB | لا (بيانات التطبيق) | لا شي | 0 |
| Visual Studio (x86 + x64) | 18.6 GB | آمن إذا ما بتستعمله | Visual Studio Installer > Modify/Uninstall workloads | حتى ~10-18 GB |
| `Program Files\JetBrains` | 7.6 GB | حسب الاستعمال | Uninstall IDEs اللي ما بتحتاجها | حتى 7 GB |
| SQL Server (`Program Files` 6.3 + `C:\SQL2019` 1.5) | 7.8 GB | إذا مش مستعمل | Uninstall من Apps | حتى 7 GB |
| `Microsoft SDKs` + `Windows Kits` + `dotnet` | ~11 GB | حسب الاستعمال | Uninstall SDKs القديمة | ~3-6 GB |
| `Program Files (x86)\Android` | 3.5 GB | إذا ما في أندرويد | SDK Manager | ≤3.5 GB |
| `ProgramData\Microsoft` | 9.4 GB | جزء منه Defender/Windows | لا يدويًا | 0 |
| `hiberfil.sys` | غير موجود (Hibernate مطفي) | - | لا شي | 0 |
| `pagefile.sys` | على L: أصلًا | - | - | 0 |
| `swapfile.sys` | 0.25 GB | - | - | 0 |
| `Windows.old` | غير موجود | - | - | 0 |
| سلة المحذوفات | ~0.01 GB | - | - | 0 |
| WSL / Docker `.vhdx` | لم يوجد في بحث العمق الضحل | - | تأكد: `wsl -l -v` | - |

## أفضل الخيارات (الأكبر والأأمن أولًا)
1. قياس نقاط الاستعادة بـ Admin وتقليصها (غالبًا أكبر مفقود).
2. الكاشات: Temp + SoftwareDistribution + `.cache` + npm/pnpm/pip (~10 GB، أمان عالي).
3. نقل TEMP/TMP وكاشات المشروع لـ L: (يمنع الامتلاء من جديد).
4. إزالة برامج ضخمة مش مستعملة: Visual Studio، SQL Server، JetBrains، Android (10-30 GB، قرارك).
5. `.copilot` و NetBeans و Downloads (~10 GB، بعد مراجعتك).

## خطة نقل كاشات المشروع إلى L: (ما نُفّذت)
- TEMP/TMP للمستخدم: `setx TEMP L:\Projects\Clipping\.data\tmp` و `setx TMP ...` (بتأخذ مفعول بعد إعادة فتح البرامج).
- npm: `npm config set cache L:\Projects\Clipping\.data\caches\npm`
- pnpm: `pnpm config set store-dir L:\Projects\Clipping\.data\caches\pnpm-store`
- pip: `setx PIP_CACHE_DIR L:\Projects\Clipping\.data\caches\pip`
- HuggingFace/whisper: `setx HF_HOME L:\Projects\Clipping\.data\models\hf` و`setx XDG_CACHE_HOME L:\Projects\Clipping\.data\caches` (`.cache` الحالي بيتنقل بنفس الخطوة).
- للمجلدات القائمة: انقلها لـ L: ثم `mklink /J <المسار القديم> <الجديد>`.
- لا يُنسخ أي `.env` ولا أسرار.

ملاحظة: الأرقام من فحص بدون صلاحيات Admin، فالبنود المعلّمة "غير مقاسة" لازم تتقاس قبل القرار.
