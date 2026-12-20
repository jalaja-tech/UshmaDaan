<div align="center">
 
# 🧣 UshmaDaan
 
### *Ushma* (warmth) + *Daan* (giving)
**Getting donated blankets and jackets from collection points to shelters, without a single bundle promised twice.**
 
[![Live Demo](https://img.shields.io/badge/Live_Demo-Open_the_App-B3364A?style=for-the-badge)](http://ushmadaan-jalaja.s3-website-ap-southeast-2.amazonaws.com/)
[![AWS Winter Hacks](https://img.shields.io/badge/AWS_Winter_Hacks-WeMakeDevs-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)](https://www.wemakedevs.org/aws/winter)
[![Problem](https://img.shields.io/badge/Problem_Statement-Blanket_Run-172A45?style=for-the-badge)](#-the-problem)
 
![Amazon S3](https://img.shields.io/badge/Amazon_S3-569A31?style=flat-square&logo=amazons3&logoColor=white)
![API Gateway](https://img.shields.io/badge/API_Gateway-A166FF?style=flat-square&logo=amazonapigateway&logoColor=white)
![Lambda](https://img.shields.io/badge/AWS_Lambda-FF9900?style=flat-square&logo=awslambda&logoColor=white)
![DynamoDB](https://img.shields.io/badge/DynamoDB-4053D6?style=flat-square&logo=amazondynamodb&logoColor=white)
![Python](https://img.shields.io/badge/Python_3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=flat-square&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white)
 
</div>
 
> The demo runs on plain HTTP (S3 website hosting) and uses sample data only.
 
---
 
## 🌨️ The Problem
 
Every winter, people donate blankets and jackets, and shelters run short of them. In between sits a volunteer group working from chat messages and spreadsheets. Two things go wrong:
 
| What goes wrong | What it causes |
|---|---|
| Two volunteers claim the **same bundle** | One drives to an empty collection point |
| A shelter's **needs change mid-route** | Items reach a shelter that no longer needs them |
 
UshmaDaan gives the group one live board showing **what each collection point has, what each shelter needs, and who has claimed which pickup**, and keeps it accurate when people act at the same time.
 
---
 
## ✨ Features
 
| 👩‍🚒 Volunteer | 🏠 Shelter | 📦 Collection point |
|---|---|---|
| See open bundles and totals | Request blankets or jackets by size | Log donations in seconds |
| Claim a bundle for a shelter | Raise or lower a request any time | See what's ready and what's claimed |
| Mark picked up, delivered or released | Track what is still unmet | Stock updates automatically |
| Return redirected items to stock | | |
 
Also included: a landing page with splash screen, About, How it works, FAQ, Contact and Privacy pages, live refresh every 5 seconds, filters for open and personal pickups, and a mobile-friendly layout.
 
---
 
## 🔐 How the Hard Part Is Solved
 
### 1. Two volunteers claim the same bundle
 
A claim is **one all-or-nothing DynamoDB transaction** with three conditions:
 
```mermaid
flowchart LR
  A[Volunteer taps Claim] --> T{One transaction}
  T -->|Bundle still OPEN?| C1[✔]
  T -->|Stock available?| C2[✔]
  T -->|Shelter still needs it?| C3[✔]
  C1 & C2 & C3 --> OK[CLAIMED<br/>stock reserved]
  T -.->|any check fails| NO[Nothing written<br/>409: already claimed]
```
 
The first request wins. The second changes nothing and sees a clear message.
 
### 2. A shelter's need changes mid-route
 
| Bundle status when the request drops | What happens |
|---|---|
| `CLAIMED`, not picked up | Released back to `OPEN` and stock restored |
| `PICKED_UP`, on the way | Marked `REDIRECT`; volunteer returns it to stock |
| `DELIVERED` | Left untouched |
 
The need update itself is conditional, so it fails safely if someone claims while it is being calculated.
 
### Bundle lifecycle
 
```mermaid
stateDiagram-v2
  [*] --> OPEN: donation logged
  OPEN --> CLAIMED: claim
  CLAIMED --> OPEN: release
  CLAIMED --> PICKED_UP: pickup
  PICKED_UP --> DELIVERED: deliver
  PICKED_UP --> REDIRECT: shelter need drops
  REDIRECT --> OPEN: return to stock
  DELIVERED --> [*]
```
 
---
 
## 🏗️ Architecture
 
```mermaid
flowchart LR
  U[👤 Browser<br/>HTML · CSS · JS] --> AM[Amazon S3<br/>static website]
  U --> AG[API Gateway<br/>HTTP API]
  AG --> L1[getDashboard]
  AG --> L2[claimBundle]
  AG --> L3[bundleStatus]
  AG --> L4[updateNeed]
  AG --> L5[addItem]
  L1 & L2 & L3 & L4 & L5 --> DB[(DynamoDB<br/>Bundles · Stock · Needs)]
```
 
| Method | Route | Lambda | Purpose |
|---|---|---|---|
| `GET` | `/dashboard` | `getDashboard` | Read stock, needs and bundles |
| `POST` | `/bundles/{id}/claim` | `claimBundle` | Claim a bundle atomically |
| `POST` | `/bundles/{id}/status` | `bundleStatus` | Pickup, deliver, release, return |
| `PUT` | `/needs` | `updateNeed` | Change a shelter's request |
| `POST` | `/items` | `addItem` | Log a donation or add a request |
 
### Data model
 
| Table | Key | Main attributes |
|---|---|---|
| `Bundles` | `bundleId` | `pointId`, `item`, `qty`, `status`, `claimedBy`, `shelterId` |
| `Stock` | `pointId` + `item` | `available`, `reserved` |
| `Needs` | `shelterId` + `item` | `requested`, `unmet` |
 
---
 
## ☁️ AWS Services Used
 
UshmaDaan runs **entirely on AWS**, with no servers to manage.
 
| AWS service | What it does in UshmaDaan |
|---|---|
| **Amazon S3** | Hosts the web app as a static website |
| **Amazon API Gateway** (HTTP API) | Public API with 5 routes and CORS |
| **AWS Lambda** (Python 3.13) | Five functions holding all business logic |
| **Amazon DynamoDB** | `Bundles`, `Stock` and `Needs` tables; **transactions** prevent double claims |
| **AWS IAM** | Execution roles giving each function access to the tables |
| **Amazon CloudWatch** | Logs for every Lambda invocation, used for debugging |
| **AWS Budgets** | Monthly cost alert on the account |
 
Region: **Asia Pacific (Sydney), `ap-southeast-2`**.
 
---
 
## 📸 Screenshots
 
![Landing page](docs/landing.png)
 
| Volunteer view | Shelter view | Collection point view |
|---|---|---|
| ![Volunteer](docs/volunteer.png) | ![Shelter](docs/shelter.png) | ![Collection point](docs/point.png) |
 
| Delivered | Two volunteers, one bundle | Need changes mid-route |
|---|---|---|
| ![Delivered](docs/delivered.png) | ![Double claim](docs/double-claim.png) | ![Redirect](docs/redirect.png) |
 
### Running on AWS
 
| Lambda | DynamoDB |
|---|---|
| <img alt="AWS Lambda functions" src="https://github.com/user-attachments/assets/1b85c7aa-3cb1-4336-9a62-0f1f4b7fcd4e" /> | <img alt="DynamoDB tables" src="https://github.com/user-attachments/assets/0fc07961-522f-4c2c-b490-bf753dbe4781" /> |
 
| API Gateway | Amazon S3 |
|---|---|
| <img alt="API Gateway routes" src="https://github.com/user-attachments/assets/f911ba5a-9de2-48fa-9e0b-6eb71d6e1a7d" /> | <img alt="S3 website hosting" src="https://github.com/user-attachments/assets/5236ce01-7a4b-44af-a129-cb072299bc4a" /> |
 
---
 
## 🚀 Try It
 
1. Open the **[live app](http://ushmadaan-jalaja.s3-website-ap-southeast-2.amazonaws.com/)** and click **Get started**.
2. **I run a collection point:** log a donation, for example 4 medium jackets.
3. **I run a shelter:** request 4 medium jackets.
4. **I'm a volunteer:** enter your name, claim the bundle, then pick it up and deliver it.
5. Open the app in a second window and try to claim the same bundle. Only one wins.
6. On the shelter page, lower a request while a bundle is on the way and watch it become **No longer needed**.
 
---
 
## 📁 Repository
 
```
UshmaDaan/
├── index.html          # the website (HTML, CSS and JavaScript)
├── backend/
│   ├── getDashboard.py
│   ├── claimBundle.py
│   ├── bundleStatus.py
│   ├── updateNeed.py
│   └── addItem.py
├── docs/               # screenshots
├── writeup.md          # project write-up
└── README.md
```
 
---
 
## 🧭 Limitations and Next Steps
 
| Today | Planned |
|---|---|
| Volunteers type a name; there is no login | Role-based accounts for volunteers, shelters and collection points |
| Broad IAM permissions for the demo | Least-privilege permission per function |
| Stuck claims are released by hand | Scheduled Lambda to expire old claims |
| Dashboard scans whole tables | Query by status, point and shelter |
| Manual console setup | AWS SAM template for one-command deploys |
| Refresh by polling | Live push updates |
 
Use demo data only; the prototype does not yet protect personal details.
 
---
 
<div align="center">
 
Built solo on **AWS** for **AWS Winter Hacks** by [Jalaja Borkar](https://github.com/jalaja-tech) 🧣
 
*Warmth, delivered.*
 
</div>
 
