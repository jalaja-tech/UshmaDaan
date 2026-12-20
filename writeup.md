# UshmaDaan: warmth, delivered without double-booking

*Ushma* means warmth. *Daan* means giving.

**One-line pitch:** a serverless AWS app that gets donated blankets and jackets from collection points to shelters, and stays accurate even when two volunteers act at the same instant.

**Built on AWS:** Amazon S3, API Gateway, Lambda, DynamoDB, IAM and CloudWatch.

---

## The problem

Winter donations pile up in one place while shelters run short in another. Volunteer groups coordinate with chat messages and spreadsheets, and two things keep breaking:

- **Two volunteers claim the same bundle.** One drives to an empty collection point.
- **A shelter's need changes mid-route.** Items arrive where they are no longer wanted.

A coordination board is easy to build. A board that stays *correct under concurrency* is the hard part, and that is what UshmaDaan solves.

## What it does

| Role | What they can do |
|---|---|
| **Collection point** | Log donations by item and size; stock updates instantly |
| **Shelter** | Raise or change a request at any time |
| **Volunteer** | See open bundles, claim one for a shelter, mark it picked up and delivered, release it, or return it |

The live board shows what is ready, what is still needed and what has been delivered, and refreshes every five seconds. Around it sits a complete website with a winter-themed landing page and splash screen, About, How it works, FAQ, Contact and Privacy pages, and animated scroll and page transitions.

## The engineering heart: correctness under concurrency

**1. Atomic claims.** Claiming a bundle runs one DynamoDB `TransactWriteItems` call with three conditions that must all hold:

- the bundle is still `OPEN`
- the collection point still has the stock
- the shelter still needs the quantity

If any check fails, nothing is written. The first request wins, and the second volunteer gets a clear "already claimed" message. I tested this with two browser windows clicking at once.

**2. Needs that change mid-route.** When a shelter lowers a request, the function reconciles every bundle already committed to it:

| Bundle state | Result |
|---|---|
| Claimed, not collected | Released back to `OPEN`, stock restored |
| Picked up, on the way | Marked `REDIRECT`; the volunteer returns it to stock |
| Delivered | Left untouched |

The update itself is conditional on the values it read, so it fails safely if someone claims during the calculation.

**3. Guarded state machine.** Each action (`pickup`, `deliver`, `release`, `return`) is allowed only from one specific status and only for the volunteer who holds the bundle. Stock moves in the same transaction as the status change, so counts never drift.

## Architecture

```
Browser (HTML · CSS · JS)  →  Amazon S3 (static website)
        │
        ▼
Amazon API Gateway (HTTP API, 5 routes, CORS)
        │
        ▼
AWS Lambda (Python 3.13) × 5
getDashboard · claimBundle · bundleStatus · updateNeed · addItem
        │
        ▼
Amazon DynamoDB: Bundles · Stock · Needs
```

Fully serverless on AWS: nothing to patch, nothing idle, and cost close to zero at small scale. Amazon S3 serves the website, Amazon API Gateway exposes five routes, AWS Lambda holds the logic and Amazon DynamoDB holds the data. IAM execution roles govern table access, CloudWatch records every invocation, and an AWS Budgets alert guards spending.

## Challenges along the way

- **Hosting pivot.** The newer Amplify console expected an npm build for a plain static page and kept failing. I moved hosting to S3 static website hosting, which suits a single-page app.
- **Browser calls to the API.** CORS configuration on API Gateway had to be exact before the page could talk to Lambda.
- **Designing the need-change rules** so no stock is ever lost or counted twice.

## Why it matters

Volunteer logistics for relief work runs on trust and group chats. The same pattern (many people claiming scarce items while demand shifts) applies to food banks, disaster relief and medicine drives. UshmaDaan shows how a few AWS services can make that coordination reliable.

## Honest limits and next steps

This is a working prototype using sample data.

- **Accounts:** role-based access for volunteers, shelters and collection points
- **Least-privilege IAM** for each function
- **Claim expiry:** a scheduled Lambda to release abandoned claims
- **Live updates** instead of polling
- **Infrastructure as code** with an AWS SAM template

**Try it:** http://ushmadaan-jalaja.s3-website-ap-southeast-2.amazonaws.com/
**Code:** https://github.com/jalaja-tech/UshmaDaan

---

## Short version (about 100 words, for small form fields)

UshmaDaan is a serverless AWS app that moves donated blankets and jackets from collection points to shelters without double-booking. Its core is a DynamoDB transaction that lets only one volunteer claim a bundle, even when two tap at once, and a reconciliation function that releases or redirects items when a shelter's need changes mid-route. Built on Amazon S3, API Gateway, Lambda and DynamoDB, it gives collection points, shelters and volunteers their own live views and keeps stock accurate at every step.

## Tagline options

- *Warmth, delivered. Never promised twice.*
- *One bundle. One volunteer. Zero double-bookings.*
- *Relief logistics that stay correct when everyone clicks at once.*
