# Google Cloud CI/CD পুনরায় চালু করার Step-by-Step Guide

এই গাইডটি EV-meta project-এর Google Cloud practice setup ভবিষ্যতে আবার
চালু করার জন্য। এখনকার production Messenger webhook Render-এ থাকবে। Google
Cloud-এ ফিরে যাওয়ার আগে সব ধাপ ক্রমানুসারে অনুসরণ করবে।

> **সতর্কতা:** Google Cloud-এ deploy করলে bill হতে পারে। Deploy করার আগে
> Billing Reports এবং Budget alerts পরীক্ষা করবে। Meta webhook পরিবর্তন
> করবে না যতক্ষণ না Cloud Run deployment ও Messenger test সফল হয়।

------------------------------------------------------------------------

## 1. বর্তমান architecture ও status

### Production এখন কোথায় চলছে

``` text
GitHub (main)
    |
    v
GitHub Actions
    |
    | Tests pass
    v
Render Auto Deploy
    |
    v
FastAPI backend
    |
    v
Meta Messenger (ATOZ + BU4)
```

-   Render backend: `https://ev-meta.onrender.com`
-   Render health endpoint: `https://ev-meta.onrender.com/`
-   Meta Messenger webhook: Render-এর `/webhooks/messenger` endpoint
-   Render production-এ কোনো পরিবর্তন করার প্রয়োজন নেই Google Cloud
    practice-এর জন্য।

### Google Cloud-এর বর্তমান অবস্থা

  -----------------------------------------------------------------------------------------------------------
  Resource                            Current state
  ----------------------------------- -----------------------------------------------------------------------
  GCP project                         `ev-showroom-ai-518208`

  Project number                      `505423358314`

  Cloud Run service                   `ev-showroom-ai` --- deleted

  Cloud Run region                    `asia-south1`

  Cloud Build trigger                 `ev-meta-main-deploy` --- disabled

  Cloud Build trigger region          `africa-south1`

  Artifact Registry repository        `ev-showroom-repo` --- preserved

  Artifact Registry region            `asia-south1`

  Image name                          `ev-showroom-ai`

  Runtime service account             `ev-showroom-cloud-run@ev-showroom-ai-518208.iam.gserviceaccount.com`

  Cloud Build deploy service account  `cloud-build-deployer@ev-showroom-ai-518208.iam.gserviceaccount.com`

  GitHub repository                   `Subrata291291/EV-meta`

  Branch                              `main`

  Build config                        `cloudbuild.yaml`

  Cloud Build connection              `ev-meta-github`

  Connected repository                `ev-meta-repo`
  -----------------------------------------------------------------------------------------------------------

### Preserved resources

-   Artifact Registry repository and existing images
-   Secret Manager secrets
-   Runtime Service Account
-   Cloud Build deploy Service Account
-   Cloud Build GitHub connection and linked repository
-   GitHub repository and `cloudbuild.yaml`

**গুরুত্বপূর্ণ:** Cloud Run service delete হয়েছে, তাই আগের Cloud Run service
URL আর ব্যবহারযোগ্য ধরে নেবে না। নতুন deployment-এর পর
`gcloud run services describe` থেকে বর্তমান URL বের করবে।

------------------------------------------------------------------------

## 2. Google Cloud-এ ফিরে যাওয়ার আগে প্রস্তুতি

### Step 2.1 --- সঠিক project নির্বাচন

PowerShell খুলে project folder-এ যাও:

``` powershell
cd C:\Users\ASUS\Desktop\ev-showroom-ai
```

Active project পরীক্ষা করো:

``` powershell
gcloud config get-value project
```

যদি `ev-showroom-ai-518208` না দেখায়, সেট করো:

``` powershell
gcloud config set project ev-showroom-ai-518208
```

Project status পরীক্ষা:

``` powershell
gcloud projects describe ev-showroom-ai-518208 --format="yaml(projectId,name,lifecycleState)"
```

Expected lifecycle state: `ACTIVE`.

### Step 2.2 --- প্রয়োজনীয় APIs পরীক্ষা

``` powershell
gcloud services list --enabled --project=ev-showroom-ai-518208
```

এই APIs enabled আছে কি না দেখো:

-   `run.googleapis.com`
-   `cloudbuild.googleapis.com`
-   `artifactregistry.googleapis.com`
-   `secretmanager.googleapis.com`

কোনো API disabled থাকলে শুধু প্রয়োজনীয় API enable করবে। উদাহরণ:

``` powershell
gcloud services enable run.googleapis.com --project=ev-showroom-ai-518208
```

অন্য API enable করতে একই command-এ সংশ্লিষ্ট API name ব্যবহার করবে।
অপ্রয়োজনীয় API enable করবে না।

### Step 2.3 --- Billing পরীক্ষা

Billing Reports:

https://console.cloud.google.com/billing/reports?project=ev-showroom-ai-518208

-   সঠিক billing account নির্বাচন করো।
-   Project filter-এ `ev-showroom-ai-518208` নির্বাচন করো।
-   `This month` দেখো।
-   Service অনুযায়ী cost পরীক্ষা করো।
-   Budget alerts আছে কি না পরীক্ষা করো।

Budget alert খরচ বন্ধ করে না; শুধু notification দেয়। Free Tier-এর বাইরে
usage হলে charge হতে পারে।

------------------------------------------------------------------------

## 3. Artifact Registry পরীক্ষা

Repository এখনও আছে কি না পরীক্ষা:

``` powershell
gcloud artifacts repositories describe ev-showroom-repo --location=asia-south1 --project=ev-showroom-ai-518208
```

Docker images দেখো:

``` powershell
gcloud artifacts docker images list asia-south1-docker.pkg.dev/ev-showroom-ai-518208/ev-showroom-repo --include-tags
```

Expected image path:

``` text
asia-south1-docker.pkg.dev/ev-showroom-ai-518208/ev-showroom-repo/ev-showroom-ai
```

Repository না থাকলে আগে থামবে। নিজে থেকে নতুন repository তৈরি করবে না;
error দেখে সিদ্ধান্ত নেবে।

------------------------------------------------------------------------

## 4. Secret Manager পরীক্ষা

Secret names list করো:

``` powershell
gcloud secrets list --project=ev-showroom-ai-518208
```

আগে ব্যবহৃত secret names:

``` text
SUPABASE_URL
SUPABASE_SERVICE_ROLE_KEY
GROQ_API_KEY
META_APP_SECRET
META_WEBHOOK_VERIFY_TOKEN
META_PAGE_TOKEN_BU4
META_PAGE_TOKEN_ATOZ
```

প্রতিটি secret-এর active version আছে কি না পরীক্ষা করতে:

``` powershell
gcloud secrets versions list SUPABASE_URL --project=ev-showroom-ai-518208
```

অন্য secret-এর নাম বসিয়ে প্রয়োজনমতো পরীক্ষা করবে।

**কখনো secret value terminal output, screenshot, GitHub বা chat-এ share
করবে না।** Secret value পরীক্ষা করার দরকার নেই; Cloud Run-এ secret
reference সঠিকভাবে যুক্ত আছে কি না যাচাই করাই যথেষ্ট।

------------------------------------------------------------------------

## 5. Runtime ও deploy Service Account পরীক্ষা

দুটি service account আছে কি না:

``` powershell
gcloud iam service-accounts list --project=ev-showroom-ai-518208
```

Expected:

``` text
ev-showroom-cloud-run@ev-showroom-ai-518208.iam.gserviceaccount.com
cloud-build-deployer@ev-showroom-ai-518208.iam.gserviceaccount.com
```

Cloud Build deploy account-এর প্রয়োজনীয় access আগে configure করা হয়েছিল:

-   Artifact Registry Writer
-   Cloud Run Admin
-   Logging Writer
-   Runtime Service Account-এর ওপর Service Account User

কোনো permission error না পাওয়া পর্যন্ত অপ্রয়োজনীয় IAM role যোগ করবে না।
Error এলে exact error দেখে প্রয়োজনীয় minimum permission ঠিক করবে।

------------------------------------------------------------------------

## 6. `cloudbuild.yaml` পরীক্ষা

Project root-এ `cloudbuild.yaml` আছে কি না:

``` powershell
Get-Content .\cloudbuild.yaml
```

বর্তমান expected configuration:

``` yaml
serviceAccount: projects/ev-showroom-ai-518208/serviceAccounts/cloud-build-deployer@ev-showroom-ai-518208.iam.gserviceaccount.com

steps:
  - name: gcr.io/cloud-builders/docker
    args:
      - build
      - -t
      - asia-south1-docker.pkg.dev/ev-showroom-ai-518208/ev-showroom-repo/ev-showroom-ai:$COMMIT_SHA
      - .

  - name: gcr.io/cloud-builders/docker
    args:
      - push
      - asia-south1-docker.pkg.dev/ev-showroom-ai-518208/ev-showroom-repo/ev-showroom-ai:$COMMIT_SHA

  - name: gcr.io/google.com/cloudsdktool/cloud-sdk
    entrypoint: gcloud
    args:
      - run
      - deploy
      - ev-showroom-ai
      - --image=asia-south1-docker.pkg.dev/ev-showroom-ai-518208/ev-showroom-repo/ev-showroom-ai:$COMMIT_SHA
      - --region=asia-south1
      - --project=ev-showroom-ai-518208
      - --service-account=ev-showroom-cloud-run@ev-showroom-ai-518208.iam.gserviceaccount.com
      - --quiet

options:
  logging: CLOUD_LOGGING_ONLY
```

YAML validation:

``` powershell
.\.venv\Scripts\python.exe -c "import yaml; yaml.safe_load(open('cloudbuild.yaml', encoding='utf-8')); print('YAML validation successful')"
```

যদি `.venv` না থাকে বা PyYAML না থাকে, আগে থামবে; নতুন package install
করার আগে environment পরীক্ষা করবে।

**`cloudbuild.yaml`-এ production configuration যাচাই না করে edit করবে
না।** এই file-এ deploy command Cloud Run service তৈরি বা update করতে
পারে।

------------------------------------------------------------------------

## 7. Cloud Run service আবার deploy করা

Cloud Build trigger enable করার আগে manual deploy করে Cloud Run service
তৈরি করা নিরাপদ।

### Step 7.1 --- Docker build এবং push

প্রথমে Docker authentication configure করো:

``` powershell
gcloud auth configure-docker asia-south1-docker.pkg.dev
```

তারপর image build করো। `$COMMIT_SHA` trigger-এর substitution manual
command-এ স্বয়ংক্রিয়ভাবে পাওয়া যায় না, তাই practice-এর জন্য একটি explicit
tag ব্যবহার করা যায়:

``` powershell
docker build -t asia-south1-docker.pkg.dev/ev-showroom-ai-518208/ev-showroom-repo/ev-showroom-ai:manual-practice .
```

Image push:

``` powershell
docker push asia-south1-docker.pkg.dev/ev-showroom-ai-518208/ev-showroom-repo/ev-showroom-ai:manual-practice
```

### Step 7.2 --- Cloud Run deploy

আগে নিশ্চিত করবে যে Secret Manager-এর secret references এবং non-secret
environment variables-এর নাম ও version জানা আছে। Secret values command
line-এ লিখবে না।

**সতর্কতা:** নিচের command-টি শুধু image এবং runtime service account উল্লেখ
করে। আগের environment variables ও secret references নতুন service-এ
স্বয়ংক্রিয়ভাবে যুক্ত হবে---এমন ধরে নেবে না। Deploy করার আগে Cloud Run
configuration পুনরায় যোগ করার প্রস্তুতি থাকতে হবে।

``` powershell
gcloud run deploy ev-showroom-ai --image=asia-south1-docker.pkg.dev/ev-showroom-ai-518208/ev-showroom-repo/ev-showroom-ai:manual-practice --region=asia-south1 --project=ev-showroom-ai-518208 --service-account=ev-showroom-cloud-run@ev-showroom-ai-518208.iam.gserviceaccount.com --min=0 --max=1 --cpu=1 --memory=512Mi --no-allow-unauthenticated
```

এই command private service তৈরি করতে পারে। তোমার Meta webhook public
HTTPS endpoint থেকে access পেতে হলে authentication/ingress configuration
সঠিকভাবে সেট করতে হবে। আগের service public ছিল কি না এবং প্রয়োজনীয় IAM
invoker access কী ছিল তা যাচাই না করে command blindly চালাবে না। Deploy
command চালানোর আগে public webhook access-এর configuration ঠিক করো।

**প্রস্তাবিত নিরাপদ পদ্ধতি:** আগে আগের Cloud Run service configuration-এর
notes বা saved command থেকে environment variables, secrets, ingress এবং
unauthenticated access পুনর্গঠন করো। এরপর deploy করো। কোনো required
setting নিশ্চিত না হলে থামবে।

### Step 7.3 --- Service status এবং URL পরীক্ষা

``` powershell
gcloud run services describe ev-showroom-ai --project=ev-showroom-ai-518208 --region=asia-south1 --format="yaml(status.latestReadyRevisionName,status.url,spec.template.spec.serviceAccountName)"
```

এখানে যাচাই করবে:

-   `latestReadyRevisionName` নতুন revision দেখাচ্ছে।
-   `status.url` নতুন service URL।
-   `serviceAccountName` হলো
    `ev-showroom-cloud-run@ev-showroom-ai-518208.iam.gserviceaccount.com`।

Root health endpoint পরীক্ষা করবে:

``` powershell
Invoke-RestMethod https://YOUR-CURRENT-CLOUD-RUN-URL/
```

`YOUR-CURRENT-CLOUD-RUN-URL`-এর জায়গায় command output-এর actual URL
বসাবে।

------------------------------------------------------------------------

## 8. Cloud Build trigger আবার Enable করা

Manual Cloud Run deployment এবং Messenger test সফল হওয়ার পরে trigger
enable করবে।

Cloud Build Triggers:

https://console.cloud.google.com/cloud-build/triggers?project=ev-showroom-ai-518208

1.  Region `africa-south1` নির্বাচন করো।
2.  `ev-meta-main-deploy` খুঁজে বের করো।
3.  তিন ডট menu খুলবে।
4.  `Enable` নির্বাচন করো।
5.  Status `Enabled` হয়েছে কি না দেখো।

Trigger settings পরীক্ষা:

-   Repository: `Subrata291291/EV-meta`
-   Branch regex: `^main$`
-   Build config: `cloudbuild.yaml`
-   Service account:
    `cloud-build-deployer@ev-showroom-ai-518208.iam.gserviceaccount.com`

Trigger enable করার পরে `main` branch-এ push করলে Cloud Build automatic
build/deploy চালাতে পারে। Production deployment হবে---এটি মনে রাখবে।

------------------------------------------------------------------------

## 9. Cloud Build automatic deployment পরীক্ষা

Cloud Build history:

https://console.cloud.google.com/cloud-build/builds?project=ev-showroom-ai-518208

PowerShell:

``` powershell
gcloud builds list --project=ev-showroom-ai-518208 --region=africa-south1 --limit=5
```

Build ID পেলে status:

``` powershell
gcloud builds describe BUILD_ID --project=ev-showroom-ai-518208 --region=africa-south1 --format="value(status)"
```

`BUILD_ID`-এর জায়গায় actual ID বসাবে।

Build logs:

``` powershell
gcloud builds log BUILD_ID --project=ev-showroom-ai-518208 --region=africa-south1
```

Build `SUCCESS` না হলে পরের ধাপে যাবে না। Exact error দেখে fix করবে।

------------------------------------------------------------------------

## 10. Meta Webhook Render থেকে Cloud Run-এ switch

**এটি সবচেয়ে গুরুত্বপূর্ণ production step।** Cloud Run deployment,
configuration, health check এবং Messenger endpoint test সফল না হওয়া
পর্যন্ত Meta Callback URL পরিবর্তন করবে না।

Meta Developer Dashboard → Messenger API Setup → Configure webhooks.

Callback URL হবে:

``` text
https://YOUR-CURRENT-CLOUD-RUN-URL/webhooks/messenger
```

-   বর্তমান URL `gcloud run services describe` থেকে নেবে।
-   Verify token হবে আগের `META_WEBHOOK_VERIFY_TOKEN`-এর একই value।
-   Verify and save করবে।
-   Webhook fields/subscriptions অকারণে পরিবর্তন করবে না।

তারপর ATOZ এবং BU4 Messenger-এ message পাঠিয়ে automatic reply পরীক্ষা
করবে।

Cloud Run-এ reply কাজ না করলে Meta webhook আবার Render URL-এ ফিরিয়ে
দেবে:

``` text
https://ev-meta.onrender.com/webhooks/messenger
```

Render production backend চালু রাখবে; Cloud Run test ব্যর্থ হলে Render-ই
fallback।

------------------------------------------------------------------------

## 11. আবার practice শেষ হলে Google Cloud বন্ধ করা

যখন practice শেষ করবে এবং Messenger webhook Render-এ ফিরিয়ে দেবে:

### Step 11.1 --- Meta webhook Render-এ ফিরিয়ে দাও

``` text
https://ev-meta.onrender.com/webhooks/messenger
```

Verify token একই রাখবে। Verify and save সফল করো এবং Messenger reply
পরীক্ষা করো।

### Step 11.2 --- Cloud Build trigger Disable

https://console.cloud.google.com/cloud-build/triggers?project=ev-showroom-ai-518208

-   Region `africa-south1`
-   Trigger `ev-meta-main-deploy`
-   Three-dot menu → Disable
-   Status `Disabled` নিশ্চিত করো।

### Step 11.3 --- Cloud Run service delete

শুধু Render webhook এবং Messenger reply নিশ্চিত হওয়ার পরে:

``` powershell
gcloud run services delete ev-showroom-ai --project=ev-showroom-ai-518208 --region=asia-south1
```

Confirmation চাইলে `y` লিখবে।

### Step 11.4 --- Render health check

``` powershell
Invoke-RestMethod https://ev-meta.onrender.com/
```

Expected:

``` json
{
  "message": "EV Showroom AI Backend is running"
}
```

### Step 11.5 --- Billing পরীক্ষা

https://console.cloud.google.com/billing/reports?project=ev-showroom-ai-518208

Artifact Registry, Secret Manager, Cloud Logging এবং অন্য resources থেকে
charge হতে পারে। Cloud Run delete ও trigger disable করলেই পুরো project-এর
সব billing বন্ধ হয় না।

------------------------------------------------------------------------

## 12. Useful links

  ----------------------------------------------------------------------------------------------------------------------------
  Purpose                             Link
  ----------------------------------- ----------------------------------------------------------------------------------------
  Google Cloud Console                https://console.cloud.google.com/

  Cloud Run                           https://console.cloud.google.com/run?project=ev-showroom-ai-518208

  Cloud Build Triggers                https://console.cloud.google.com/cloud-build/triggers?project=ev-showroom-ai-518208

  Cloud Build History                 https://console.cloud.google.com/cloud-build/builds?project=ev-showroom-ai-518208

  Artifact Registry                   https://console.cloud.google.com/artifacts?project=ev-showroom-ai-518208

  Secret Manager                      https://console.cloud.google.com/security/secret-manager?project=ev-showroom-ai-518208

  Billing Reports                     https://console.cloud.google.com/billing/reports?project=ev-showroom-ai-518208

  Billing Budgets                     https://console.cloud.google.com/billing/budgets

  GitHub Actions                      https://github.com/Subrata291291/EV-meta/actions

  Render Dashboard                    https://dashboard.render.com/
  ----------------------------------------------------------------------------------------------------------------------------

------------------------------------------------------------------------

## 13. Safety checklist

Google Cloud-এ ফিরে যাওয়ার সময়:

-   [ ] Billing account ও current cost পরীক্ষা করেছি।
-   [ ] সঠিক project `ev-showroom-ai-518208` নির্বাচন করেছি।
-   [ ] APIs enabled আছে।
-   [ ] Artifact Registry repository আছে।
-   [ ] Secret Manager secrets এবং active versions আছে।
-   [ ] Runtime ও deploy Service Accounts আছে।
-   [ ] `cloudbuild.yaml` পরীক্ষা করেছি।
-   [ ] Cloud Run environment variables ও secret references পুনরায়
    configure করেছি।
-   [ ] Cloud Run public webhook access ঠিক করেছি।
-   [ ] Cloud Run health check সফল।
-   [ ] Cloud Build trigger enable করেছি।
-   [ ] Build `SUCCESS` হয়েছে।
-   [ ] ATOZ এবং BU4 Messenger test সফল।
-   [ ] তারপরই Meta webhook Cloud Run-এ switch করেছি।

Practice শেষ হলে:

-   [ ] Meta webhook Render-এ ফিরিয়েছি।
-   [ ] Render Messenger reply পরীক্ষা করেছি।
-   [ ] Cloud Build trigger disable করেছি।
-   [ ] Cloud Run service delete করেছি।
-   [ ] Billing Reports পরীক্ষা করেছি।

------------------------------------------------------------------------

## Final reminder

তোমার production workflow এখন:

``` text
GitHub → GitHub Actions → Render → Meta Messenger
```

Google Cloud-এ practice করতে চাইলে Render বন্ধ করার প্রয়োজন নেই। Google
Cloud-এ আলাদা deployment তৈরি করে পরীক্ষা করবে, এবং সব test সফল না হওয়া
পর্যন্ত Meta webhook Render-এই রাখবে।

**কোনো command বা configuration নিয়ে সন্দেহ হলে থামবে এবং exact output
দেখে পরের ধাপ নেবে।** Secret values, access tokens, service-role keys বা
verify tokens কখনো public করবে না।
