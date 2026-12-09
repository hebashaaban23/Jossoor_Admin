# دليل استخدام لوحة تحكم جسور (Jossoor Admin)

آخر تحديث: 9 ديسمبر 2026

## نظرة عامة

لوحة التحكم (App اسمها `jossoor_admin`) هي اللي بتحوّل جسور CRM لـ SaaS: كل عميل بيسجّل بياخد Site خاصة بيه على رابط `<الاسم>.jossoor.com`، بقاعدة بيانات منفصلة، وبحدود الباقة اللي مشترك فيها.

اللوحة بتشتغل على Site لوحدها (مثلاً `admin.jossoor.com`) في نفس الـ bench اللي عليه Sites العملاء. ومحدش بيدخلها غير فريق جسور.

**اللي بتعمله:**

- صفحة تسجيل عامة `/signup` بالعربي، بتأكيد الإيميل وحماية من الـ Spam.
- إنشاء Site العميل أوتوماتيك من Site جاهزة اسمها الـ Template، في حوالي دقيقتين.
- كتابة حدود الباقة (عدد المستخدمين والميزات) في إعدادات Site العميل، والـ CRM بيطبّقها.
- إدارة العميل بعد كده: إعادة إرسال إيميل الترحيب، والإيقاف، والتشغيل، والأرشفة.
- إيقاف التجارب اللي خلصت كل يوم أوتوماتيك.
- API لموقع جسور عشان فورم التسجيل اللي عليه يوصل للوحة.

**رحلة العميل باختصار:**

1. العميل يفتح `/signup` (أو فورم موقع جسور) ويكتب اسم الشركة والرابط واسمه وإيميله.
2. بيوصله إيميل فيه لينك تأكيد، صالح 48 ساعة.
3. لما يضغط عليه، اللوحة بتعمل الـ Site في الخلفية، وهو شايف صفحة "جاري تجهيز نظامك".
4. أول ما الـ Site تجهز، بيوصله إيميل ترحيب فيه لينك يعمل منه كلمة السر.
5. بيدخل على `<الاسم>.jossoor.com/crm` ويبدأ الفترة التجريبية.

## الإعداد لأول مرة

الإعداد بيتعمل مرة واحدة على السيرفر: تسطيب الـ App، وSite للوحة التحكم، وSite للـ Template، وبعدين Jossoor Settings. كل الأوامر من فولدر الـ bench.

### 1. تسطيب الـ App

```bash
bench pip install -e apps/jossoor_admin
```

وتأكدي إن `jossoor_admin` في آخر سطر في `sites/apps.txt`، وإن الملف بينتهي بسطر جديد.

### 2. Site لوحة التحكم

```bash
bench new-site admin.jossoor.com --install-app jossoor_admin
```

### 3. Site الـ Template

الـ Template هي النسخة اللي كل عميل جديد بيبدأ منها. ظبطي فيها الإعدادات والـ Layouts والحالات والمصادر، **من غير أي بيانات حقيقية**، لأن كل حاجة فيها بتتنسخ لكل عميل.

```bash
bench new-site template.jossoor.com --install-app crm --install-app frappe_whatsapp --install-app jossoor_social
```

بعد أي تعديل على الـ Template لازم تدوسي **Refresh Template Backup** في Jossoor Settings، وإلا العملاء الجداد هيتعملوا من النسخة القديمة.

### 4. Jossoor Settings

افتحي `/app/jossoor-settings` على لوحة التحكم:

| الحقل | بيتحط فيه إيه |
| --- | --- |
| Domain | `jossoor.com` على السيرفر، أو `localhost` على اللابتوب (الـ Sites بتبقى `acme.localhost:8007`) |
| Public Sign-up Enabled | مفعّل = صفحة `/signup` شغالة. اقفليه لو عايزة توقفي التسجيل مؤقتاً |
| Default Plan | الباقة اللي أي عميل جديد بياخدها لما يسجّل |
| Support Email | بيظهر للعميل في صفحة التسجيل وإيميل الترحيب |
| Bench Command | `bench`، أو المسار الكامل (`/usr/local/bin/bench`) لو الـ worker مش لاقيه |
| DB Root Password | باسورد MariaDB root، لازم عشان `bench new-site`. لو فاضي بيستخدم `root_password` من `common_site_config.json` |
| Template Site | اسم Site الـ Template، مثلاً `template.jossoor.com` |
| Template Backup | بيتملي لوحده لما تدوسي Refresh Template Backup |
| Website API Key | المفتاح السري لربط موقع جسور (شوف "ربط موقع جسور") |
| Reserved Sub-domains | أسماء محدش يقدر يسجّل بيها، سطر لكل اسم (`www`، `admin`، `api`…) |

في الآخر اعملي **Save**، وبعدين **Refresh Template Backup**.

### 5. الإيميل

لازم Email Account على لوحة التحكم (`/app/email-account`) متعلّم عليه **Enable Outgoing** و**Default Outgoing**، عشان إيميلات التأكيد والترحيب. ويُفضّل نفس الحاجة على الـ Template، عشان كل عميل يتعمل ومعاه إيميل شغال ("نسيت كلمة السر" وإشعارات الـ CRM). لو Gmail أو Google Workspace، محتاجة App Password مش باسورد الحساب.

### 6. الـ Worker

إنشاء الـ Sites بيشتغل على الـ background worker (طابور `long`)، فلازم `bench start` (أو supervisor على السيرفر) يكون شغال. وبعد أي تحديث لكود `jossoor_admin` اعملي restart للـ worker، لأنه مابيقراش الكود الجديد لوحده.

## الباقات (Jossoor Plan)

الباقة بتحدد 3 حاجات لكل عميل: مدة التجربة، وأقصى عدد مستخدمين، والميزات المدفوعة المتاحة. تتعمل من `/app/jossoor-plan`.

| الحقل | المعنى |
| --- | --- |
| Plan Name | اسم الباقة، ومينفعش يتكرر |
| Active | الباقة متاحة للاستخدام |
| Monthly Price + Currency | السعر الشهري بالجنيه أو الريال أو الدولار. للعرض بس دلوقتي، لحد ما الدفع يتربط |
| Trial Days | أيام التجربة المجانية. بعدها الـ Site بتتوقف لوحدها |
| Max Users | أقصى عدد مستخدمين نشطين (System Users) على Site العميل. لازم 1 على الأقل |
| Other Features | مفاتيح ميزات زيادة، سطر لكل واحدة، لميزات هتتضاف بعدين |

### الميزات المدفوعة

كل ميزة Checkbox في الباقة. لو مش متعلّمة، الـ CRM بيرفض طلباتها برسالة *"Your plan does not include this feature"*.

| الميزة | المفتاح | اللي بيتقفل لو مش في الباقة |
| --- | --- | --- |
| Official WhatsApp (Meta) | `whatsapp_official` | حملات وقوالب WhatsApp الرسمي، وكل `frappe_whatsapp` |
| Facebook Lead Ads Sync | `facebook_leads` | مزامنة الـ Leads من Facebook وتفعيل أي Lead Sync Source |
| Advanced Reports | `advanced_reports` | صفحة التقارير. الـ Dashboard العادية مفتوحة |
| Mobile App | `mobile_app` | كل APIs أبلكيشن الموبايل |

WhatsApp الشخصي (الربط بموبايل الموظف) مش ميزة مدفوعة، ومتاح في كل الباقات.

### لما تعدّلي باقة

أي تعديل على باقة بيتطبّق أوتوماتيك على كل العملاء اللي عليها وحالتهم Trial أو Active أو Suspended: حدودهم الجديدة بتتكتب في إعدادات الـ Site بتاعتهم في الخلفية خلال ثواني. ونفس الكلام لما تغيّري باقة عميل واحد من صفحته.

لو قلّلتي Max Users تحت عدد المستخدمين الحاليين عند عميل، مفيش مستخدم بيتعطّل. العميل بس مش هيقدر يضيف أو يفعّل مستخدم لحد ما يرجع تحت الحد.

## العملاء (Jossoor Tenant)

كل عميل ليه سجل واحد في `/app/jossoor-tenant`، اسمه هو الـ Sub-domain (مثلاً `acme`). السجل بيتعمل لوحده من صفحة التسجيل أو من موقع جسور، أو تعمليه إنتي بإيدك وتدوسي Create Site.

**مسار الحالات:**


| من | إلى | إمتى |
| --- | --- | --- |
| Pending Verification | Queued | العميل أكّد الإيميل (أو دوستي Create Site) |
| Queued | Provisioning | الـ worker بدأ الإنشاء |
| Provisioning | Trial | الـ Site جاهزة |
| Provisioning | Failed | حصل خطأ |
| Failed | Queued | Retry |
| Trial | Active | العميل دفع (تمسحي Trial Ends On) |
| Trial | Suspended | التجربة خلصت (المهمة اليومية)، أو Suspend |
| Active | Suspended | Suspend |
| Suspended | Trial / Active | Resume |
| Suspended أو Failed | Archived | Archive |

### الحالات

| الحالة | معناها |
| --- | --- |
| Pending Verification | سجّل ولسه ماأكدش الإيميل. بيتمسح لوحده بعد 7 أيام |
| Queued | أكّد، ومستني دوره في الـ worker |
| Provisioning | الـ Site بتتعمل دلوقتي |
| Trial | شغال في الفترة التجريبية لحد Trial Ends On |
| Active | شغال من غير تاريخ نهاية تجربة |
| Suspended | موقوف. الـ Site في Maintenance mode ومحدش يقدر يدخلها، والبيانات سليمة |
| Archived | اتعمله Backup كامل والـ Site اتمسحت |
| Failed | حصل خطأ أثناء الإنشاء. التفاصيل في Last Error |

### الأزرار

| الزرار | بيظهر في | بيعمل إيه |
| --- | --- | --- |
| Create Site / Retry | Pending Verification، Failed | بيحط العميل في طابور الإنشاء. لو الـ Site اتعملت قبل كده، بيكمّل من الخطوة اللي وقف عندها |
| Open Site | Trial، Active | بيفتح `/crm` بتاع العميل في تاب جديد |
| Resend Welcome E-mail | Trial، Active | لينك "اعمل كلمة السر" جديد وإيميل الترحيب تاني. للعميل اللي ضيّع الإيميل أو اللينك بتاعه خلص |
| Suspend | Trial، Active | بيحط الـ Site في Maintenance mode |
| Resume | Suspended | بيشغّل الـ Site تاني. الحالة بترجع Trial لو التجربة لسه ماخلصتش، وإلا Active |
| Archive | Suspended، Failed | Backup كامل (قاعدة البيانات والملفات)، وبعدين `drop-site`. الـ Backup بيتحفظ في فولدر `archived` بتاع الـ bench |

**لما العميل يدفع:** امسحي Trial Ends On وغيّري الباقة لو لازم. لو كان Suspended، دوسي Resume وهيبقى Active.

**عشان تمسحي عميل نهائياً:** Suspend، بعدها Archive، بعدها Delete للسجل. السجل مش بيتمسح والـ Site لسه شغالة.

## صفحة التسجيل (/signup)

الصفحة على `admin.jossoor.com/signup`، بالعربي، ومفتوحة لأي حد من غير Login.

**العميل بيكتب:** اسم الشركة، ورابط النظام، واسمه، والإيميل، والموبايل.

- **الرابط بيتقترح لوحده** من اسم الشركة، وبيتفحص وهو بيكتب: بيظهر ✓ لو متاح، أو سبب الرفض (محجوز، ماخوذ، أو حروف مش مسموح بيها).
- **شروط الرابط:** من 3 لـ 30 حرف، حروف إنجليزي صغيرة وأرقام وشرطة (-)، ويبدأ بحرف.
- **إيميل واحد لكل عميل:** الإيميل اللي عنده نظام شغال مايقدرش يسجّل تاني.

### إيميل التأكيد

الـ Site مش بتتعمل غير لما العميل يضغط على لينك التأكيد. اللينك صالح 48 ساعة ولمرة واحدة. بعد الضغط بيشوف صفحة "جاري تجهيز نظامك" لحد ما تتحول لـ "نظامك جاهز" وزرار يفتح الـ CRM.

من غير Email Account على لوحة التحكم:

- على السيرفر: التسجيل بيرجع خطأ، ومفيش أي حاجة بتتسجل.
- على اللابتوب (Developer mode): التسجيل بينجح وبيرجّع لينك التأكيد في الرد (`dev_verify_link`)، عشان تقدري تجرّبي.

### الحماية من الـ Spam

| الحماية | التفاصيل |
| --- | --- |
| حد المحاولات | 5 تسجيلات في الساعة من نفس الـ IP، و20 محاولة تأكيد |
| حقل مخفي (Honeypot) | حقل مش بيظهر للناس. لو اتملى يبقى Bot: الرد بيبان ناجح ومفيش حاجة بتتسجل |
| تأكيد الإيميل | مفيش Site بتتعمل من غير إيميل حقيقي |
| التنضيف | التسجيلات اللي ماتأكدتش في 7 أيام بتتمسح، والرابط بيرجع متاح |

**لو عايزة تقفلي التسجيل مؤقتاً:** شيلي علامة Public Sign-up Enabled من Jossoor Settings. الصفحة هتقول "التسجيل مقفول حالياً"، وإنتي تقدري تضيفي عملاء بإيدك من Jossoor Tenant.

## ربط موقع جسور (API التسجيل)

فورم التسجيل على موقع جسور بيبعت بيانات العميل لـ `website_signup` على لوحة التحكم، وبيتعمل بيها سجل Jossoor Tenant بالظبط زي صفحة `/signup`: نفس الفحص، ونفس إيميل التأكيد، ونفس الإنشاء بعد التأكيد.

**الطلب لازم يتبعت من سيرفر الموقع، مش من متصفح العميل**، لأن فيه مفتاح سري. لو المفتاح اتحط في JavaScript الصفحة، أي حد يقدر ياخده ويسجّل من غير حدود.

### الإعداد

1. في Jossoor Settings، جزء **Website Integration**، اكتبي في **Website API Key** مفتاح طويل عشوائي (مثلاً ناتج `openssl rand -hex 32`) واعملي Save.
2. ادي نفس المفتاح لمطوّر الموقع يحطه في إعدادات السيرفر (Environment variable)، مش في الكود.
3. لو الحقل فاضي، `website_signup` مقفول وبيرجّع 403.

### الطلب

```http
POST https://admin.jossoor.com/api/method/jossoor_admin.signup.website_signup
Content-Type: application/json
X-Jossoor-Key: <Website API Key>

{
  "company_name": "شركة النخبة للعقارات",
  "subdomain": "elnokhba",
  "full_name": "أحمد محمد",
  "email": "ahmed@elnokhba.com",
  "phone": "01012345678",
  "plan": "Pro",
  "client_ip": "41.33.10.20"
}
```

| الحقل | لازم؟ | ملاحظات |
| --- | --- | --- |
| company_name | أيوه | لحد 140 حرف |
| subdomain | أيوه | 3–30 حرف: حروف إنجليزي صغيرة وأرقام و-، ويبدأ بحرف |
| full_name | أيوه | اسم المسؤول اللي هيدخل النظام |
| email | أيوه | بيتبعتله إيميل التأكيد، وبيبقى اسم الدخول |
| phone | لأ | لحد 30 حرف |
| plan | لأ | اسم الباقة اللي اختارها من صفحة الأسعار. لو مش موجودة أو مش Active، بياخد Default Plan |
| client_ip | لأ | IP العميل الحقيقي، بيتسجل في Sign-up IP |

### الرد

| الحالة | HTTP | الـ Body |
| --- | --- | --- |
| نجح | 200 | `{"message": {"ok": true}}` |
| بيانات غلط (الرابط ماخوذ أو محجوز، إيميل غلط أو مسجّل…) | 400 | `{"message": {"ok": false, "message": "<السبب>"}}` |
| المفتاح غلط أو ناقص | 403 | خطأ Frappe العادي |
| التسجيل مقفول من Jossoor Settings | 403 | خطأ Frappe العادي |
| أكتر من 300 طلب في الساعة من سيرفر الموقع | 429 | محاولات كتير |

بعد النجاح، الموقع يعرض للعميل "راجع إيميلك". لينك التأكيد بيودّيه لصفحة "جاري تجهيز نظامك" على لوحة التحكم.

### فحص الرابط وهو بيكتب (اختياري)

```http
GET https://admin.jossoor.com/api/method/jossoor_admin.signup.check_subdomain?subdomain=elnokhba
```

بيرجّع `{"ok": true, "site": "elnokhba.jossoor.com"}` أو `{"ok": false, "message": "..."}`. مش محتاج مفتاح، ومحدود بـ 60 طلب في الساعة لكل IP. لو هيتنادى من متصفح العميل على `jossoor.com`، لازم تسمحي بالـ CORS على لوحة التحكم:

```bash
bench --site admin.jossoor.com set-config allow_cors '"https://jossoor.com"'
```

## جوّه Site العميل

الحدود بيطبّقها الـ CRM نفسه من القيم اللي لوحة التحكم كتبتها في `site_config.json` بتاع العميل. الكود في `crm/saas/` جوّه الـ crm.

| المفتاح في site_config | مثال |
| --- | --- |
| `jossoor_tenant` | `acme` |
| `jossoor_plan` | `Pro` |
| `jossoor_max_users` | `10` |
| `jossoor_features` | `["whatsapp_official", "mobile_app"]` |
| `jossoor_trial_ends_on` | `2026-12-23` |
| `host_name` | `https://acme.jossoor.com` |

**على Site مفهاش `jossoor_plan`** (زي عملائك الحاليين اللي على سيرفراتهم) مفيش أي حدود خالص.

### حد المستخدمين

لما العميل يضيف أو يفعّل مستخدم (System User) وعدد المستخدمين النشطين وصل للحد، بيظهرله: *"Your plan allows N active users. Disable a user or upgrade your plan."* الفحص شغال في كل الطرق: شاشة المستخدمين في الـ CRM، والدعوات، والـ Desk، والـ Data Import.

**مش بيتحسبوا:** Administrator، ومستخدمين الـ Website، والمستخدمين المتعطلين.

### الميزات المدفوعة

كل طلب API بيتفحص قبل ما يتنفذ. لو تابع لميزة مش في الباقة، بيرجع 403 برسالة *"Your plan does not include this feature. Please upgrade your plan."* والـ Jobs التلقائية بتاعة الميزة بتقف (مزامنة Facebook، وحملات WhatsApp الرسمي).

**حدود النسخة الحالية:** الصفحات والأزرار بتاعة الميزة لسه ظاهرة في الواجهة، والمستخدم بيشوف رسالة الخطأ لما يفتحها.

### معرفة الباقة من الواجهة

`crm.saas.limits.get_plan_info` بيرجّع الباقة، والحد، وعدد المستخدمين الحالي، والميزات، وتاريخ نهاية التجربة. تنفع لعرض "3 من 5 مستخدمين" أو إخفاء الميزات.

```json
{"is_saas": true, "plan": "Test Limits", "max_users": 1, "active_users": 1, "features": [], "trial_ends_on": "2026-12-23"}
```

### حساب العميل الأول

أثناء الإنشاء، اللوحة بتشغّل `crm.saas.tenant_setup.setup_tenant` على Site العميل:

- باسورد Administrator بيتغيّر لقيمة عشوائية، فباسورد الـ Template مابيشتغلش عند أي عميل.
- حساب العميل بيتعمل بالإيميل اللي سجّل بيه، بصلاحيات System Manager وSales Manager وSales User.
- اسم الشركة بيتحط في System Settings.

## المهام التلقائية

مهمتين بيشتغلوا كل يوم على لوحة التحكم، لازم الـ Scheduler يبقى شغال عليها (`bench --site admin.jossoor.com enable-scheduler`).

| المهمة | بتعمل إيه |
| --- | --- |
| `suspend_ended_trials` | أي عميل حالته Trial وTrial Ends On عدّى، بيتحط في Maintenance mode وحالته بتبقى Suspended. البيانات سليمة |
| `purge_unverified_signups` | بتمسح التسجيلات اللي فضلت Pending Verification أكتر من 7 أيام، فالرابط بيرجع متاح |

لو إيقاف عميل فشل، الخطأ بيتسجل في Error Log بعنوان "Could not suspend <الـ Site>"، وباقي العملاء بيكمّلوا عادي.

## حل المشاكل

| المشكلة | السبب | الحل |
| --- | --- | --- |
| العميل Failed وLast Error فيه "No template backup" | الـ Template مش متحددة، أو ماتعملهاش Backup | حددي Template Site في Jossoor Settings، ودوسي Refresh Template Backup، وبعدين Retry |
| العميل واقف على Queued | الـ worker مش شغال | شغّلي `bench start` (أو supervisor على السيرفر) |
| Last Error فيه `bench command not found` | الـ worker مش لاقي `bench` في الـ PATH | حطي المسار الكامل في Bench Command، مثلاً `/usr/local/bin/bench` |
| Last Error فيه `Access denied for user 'root'` | باسورد MariaDB غلط | صحّحي DB Root Password |
| Last Error فيه `App jossoor_admin is not installed` | نسخة قديمة من الكود في الـ worker | اعملي restart للـ worker وبعدين Retry |
| العميل ماوصلوش إيميل الترحيب | مفيش Email Account، أو الإيميل راح Spam | شوفي Error Log "Welcome e-mail not sent" (فيه اللينك)، أو دوسي Resend Welcome E-mail |
| لينك "اعمل كلمة السر" بيقول منتهي | اللينك صالح 20 دقيقة بس (إعداد Frappe الافتراضي) | Resend Welcome E-mail، أو العميل يستخدم "نسيت كلمة السر" |
| أي رابط محلي (`acme.localhost:8007`) بيفتح Site تانية | `default_site` متحددة في `common_site_config.json`، فـ `bench serve` بيخدمها لكل الروابط | `bench set-config -g default_site ""` وrestart لـ `bench start`. اللوحة بترجّعها لوحدها لو `new-site` غيّرها |
| `App crm is not installed` على Site عميل | غالباً الرابط بيفتح Site تانية (السطر اللي فوق)، أو Cache قديم | اتأكدي بـ `bench --site <site> list-apps`، وبعدين `bench --site <site> clear-cache` |
| مستخدم عند العميل بياخد "Your plan does not include this feature" | الميزة مش في باقته | علّمي الميزة في الباقة، أو غيّري باقة العميل. بيتطبّق خلال ثواني |
| موقع جسور بياخد 403 من `website_signup` | Website API Key فاضي أو مختلف عن اللي في الموقع | اكتبي المفتاح في Jossoor Settings وادي نفسه للمطوّر |

**بعد أي تحديث لـ `jossoor_admin`:** `bench --site admin.jossoor.com migrate` لو فيه حقول جديدة، وrestart للـ worker في كل الأحوال.

## الخطوات الجاية

النسخة الحالية بتعمل التسجيل والإنشاء وحدود الباقات وربط الموقع. ده اللي فاضل قبل الإطلاق، بالترتيب المقترح.

| # | الخطوة | المحتاج | الحالة |
| --- | --- | --- | --- |
| 1 | إخفاء الميزات المقفولة من واجهة الـ CRM، وصفحة "باقتي" في الإعدادات: اسم الباقة، والأيام الفاضلة في التجربة، وعدد المستخدمين من الحد، وزرار ترقية | تعديل في الـ Vue + `bench build` | الجاية |
| 2 | Commit ونظام نسخ لـ `jossoor_admin`، وتجميع تعديلات crm في Commits واضحة | git | مطلوب قريب |
| 3 | الدفع: Paymob أو Fawry لمصر، وMoyasar أو Tap للخليج، وتحويل Trial لـ Active أوتوماتيك بعد الدفع | حساب عند بوابة الدفع | مؤجلة. لحد ما تتعمل، التحويل يدوي (شوف جزء العملاء) |
| 4 | السيرفر: Wildcard DNS وSSL لـ `*.jossoor.com`، وnginx، وsupervisor، وBackups لكل Site على S3 | سيرفر ودومين | مؤجلة. من غيره مفيش عميل حقيقي يقدر يسجّل |
| 5 | نشر التحديثات: `bench migrate` على كل Sites العملاء مرة واحدة، ونسخة Staging للتجربة قبلها | — | لما يبقى فيه أكتر من عميل |
| 6 | حاجات صغيرة متأجلة: صلاحيات الـ Tags، وWebhooks بتاعة Exotel وTwilio، وتنضيف `console.log` و`print` | — | مؤجلة بقرار |
| 7 | قانوني: شروط الاستخدام، وسياسة الخصوصية، ومكان تخزين بيانات عملاء السعودية (PDPL) | قرار الإدارة | قبل الإطلاق للعامة |

**قبل أي عميل حقيقي كمان:** Email Account مفعّل عليه Default Outgoing على لوحة التحكم وعلى الـ Template، وبعدين Refresh Template Backup.
