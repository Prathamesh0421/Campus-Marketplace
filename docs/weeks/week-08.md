# Week 8 — Cloud Deployment & v1.0 Release (CM Sprint 8)

**Sprint goal:** Deploy Campus Marketplace to one AWS environment entirely with Terraform and a GitHub Actions deploy
pipeline, verify it with smoke tests, tear it down cleanly, and ship `v1.0.0` with a complete evidence package.

| | |
|---|---|
| Epic | E8 Cloud deployment & v1.0 release |
| Estimated effort | ~55 hours (40 points + heavy learning time) |
| Release at end | **`v1.0.0`** |
| Spec sections | §17, §18, §19 |
| Gates | **Budget alert exists before the first `terraform apply`.** Cloud design doc approved. Human approves every apply/destroy |

Scope is deliberately **lighter** (decided in planning): one environment, no CloudFront, no autoscaling, minimal
dashboards. Deeper cloud work is in `docs/appendix/cloud-deep-dive.md` for after the break.

---

## Concept primers

| Concept | What you should be able to explain | Read more |
|---|---|---|
| Cloud basics | regions, availability zones, shared responsibility model, pay-per-use | AWS "Overview of Amazon Web Services" whitepaper |
| IAM | users, roles, policies, least privilege, MFA, why root is locked away | AWS IAM user guide |
| Networking | VPC, CIDR, public vs private subnets, route tables, internet & NAT gateways, security groups | AWS VPC user guide |
| DNS & TLS | Route 53 records, ACM certificates, HTTPS termination at the ALB | AWS docs |
| Load balancers | listeners, rules, target groups, health checks, WebSocket support, idle timeout | AWS ALB docs |
| Containers on AWS | ECR, ECS clusters, task definitions, services, Fargate, one-off tasks | AWS ECS developer guide |
| Managed data | RDS (backups, parameter groups, extensions), ElastiCache, S3 bucket policies | AWS docs |
| Secrets | Secrets Manager, injecting secrets into tasks | AWS docs |
| Infrastructure as Code | why Terraform; providers, resources, modules, variables, outputs, state, plan/apply/destroy | developer.hashicorp.com/terraform/tutorials |
| Remote state & locking | why state must be shared and locked | Terraform S3 backend docs |
| CI/CD | build once, deploy the same artifact; OIDC instead of access keys | GitHub docs "OpenID Connect in AWS" |
| Deployment safety | migrations before traffic, health checks, rollback | — |
| Cost awareness | what costs money while idle (NAT, ALB, RDS, Redis, tasks); budgets; teardown | AWS Pricing Calculator |

---

## Tickets

| ID | Type | Summary | Pts | Labels |
|---|---|---|---|---|
| S8-01 | Task | Cloud primer, AWS account hardening, and cloud design doc | 3 | infra, cloud, learning |
| S8-02 | Task | Production Docker images and settings | 3 | infra |
| S8-03 | Task | Terraform bootstrap (state) and network module | 5 | infra, cloud |
| S8-04 | Task | Terraform data module: RDS, ElastiCache, S3, Secrets Manager | 5 | infra, cloud |
| S8-05 | Task | Terraform compute and edge: ECR, ECS services, ALB, ACM, Route 53, IAM | 8 | infra, cloud |
| S8-06 | Task | Deploy workflow with migrations, smoke tests, and rollback | 5 | infra, process |
| S8-07 | Task | SES email, CloudWatch alarms, log retention | 3 | infra, observability |
| S8-08 | Task | Cloud evidence run and teardown record | 3 | testing, cloud |
| S8-09 | Task | v1.0.0 release, README, demo video, evidence index, resume bullets | 3 | docs, process |
| S8-10 | Task | Final retrospective and whole-system explain-back | 2 | learning, process |
| | | **Total** | **40** | |

### Acceptance criteria

**S8-01 — Cloud primer, AWS account hardening, and cloud design doc** (3 pts · spec: SPEC §17)
- [ ] Root MFA, admin via IAM Identity Center or IAM user with MFA, budget alert before any apply
- [ ] Design doc for the AWS topology approved (incl. NAT trade-off and cost estimate from current pricing)

**S8-02 — Production Docker images and settings** (3 pts · spec: SPEC §17.1)
- [ ] Multi-stage, non-root backend image; nginx web image with the React build
- [ ] prod settings: secure cookies, HSTS, allowed hosts, S3/SES/Secrets via env; manage.py check --deploy passes

**S8-03 — Terraform bootstrap (state) and network module** (5 pts · spec: SPEC §17.2)
- [ ] bootstrap creates versioned, encrypted state bucket with locking
- [ ] network: VPC, 2 AZ public/private subnets, one NAT, route tables, security groups
- [ ] terraform plan reviewed in PR; tags applied

**S8-04 — Terraform data module: RDS, ElastiCache, S3, Secrets Manager** (5 pts · spec: SPEC §17.1)
- [ ] RDS Postgres private, encrypted, pgvector enabled by migration; managed password secret
- [ ] ElastiCache Redis private with TLS; S3 media private with CORS + lifecycle
- [ ] Secrets for Django key and Gemini key

**S8-05 — Terraform compute and edge: ECR, ECS services, ALB, ACM, Route 53, IAM** (8 pts · spec: SPEC §17.1)
- [ ] ECS services api(2), worker, beat, web; migrate one-off task definition
- [ ] ALB HTTPS with path rules and WebSocket support, idle timeout 120 s, HTTP→HTTPS
- [ ] Least-privilege task roles; GitHub OIDC deploy role

**S8-06 — Deploy workflow with migrations, smoke tests, and rollback** (5 pts · spec: SPEC §17.3)
- [ ] workflow_dispatch: build + push SHA-tagged images, run migrate, update services, wait stable
- [ ] Smoke tests (health, auth, listing, search, socket) gate success; failure redeploys previous task definition

**S8-07 — SES email, CloudWatch alarms, log retention** (3 pts · spec: SPEC §14, §17.1)
- [ ] SES sandbox sends verification to verified addresses
- [ ] Alarms: ALB 5xx, target p95, RDS CPU/connections, ECS running count; logs 7-day retention

**S8-08 — Cloud evidence run and teardown record** (3 pts · spec: SPEC §17.4, §18)
- [ ] Playwright smoke against AWS; optional k6 chat run with environment declared
- [ ] terraform destroy executed; cloud-sessions log updated

**S8-09 — v1.0.0 release, README, demo video, evidence index, resume bullets** (3 pts · spec: SPEC §18–19)
- [ ] Release v1.0.0 with changelog; README architecture overview and diagrams
- [ ] evidence/README.md links every claim to its artifact; resume bullets use measured numbers

**S8-10 — Final retrospective and whole-system explain-back** (2 pts · spec: CLAUDE.md §2)
- [ ] Human explains the full request path for search, offer, and chat without notes
- [ ] Final retro and list of post-break learning goals

---

## Build order (slices)

| Day | Slices |
|---|---|
| 1 | S8-01 cloud primer + account hardening + budget alert + cloud design doc → S8-02 prod images/settings |
| 2 | S8-03 Terraform bootstrap + network (plan only; apply after review) |
| 3 | S8-04 data module → first `apply` of network + data (then destroy at end of day) |
| 4 | S8-05 compute + edge (biggest slice; split ECR/ECS → ALB/ACM/Route 53 → IAM/OIDC) |
| 5 | S8-06 deploy workflow → first full deployment → S8-07 SES + alarms |
| 6 | S8-08 cloud evidence + teardown → S8-09 v1.0.0 release, README, demo video, evidence index |
| 7 | S8-10 final retro + whole-system explain-back · buffer |

**Cost rule:** apply in the morning, destroy at the end of the day (the state bucket stays). Log each session in
`docs/runbooks/cloud-sessions.md`.

---

## Break-it exercises

1. **Missing permission:** remove `s3:PutObject` from the worker role. *Predict:* where does the failure show up? Find it
   in CloudWatch Logs; restore it via Terraform (not the console).
2. **Bad deploy:** deploy an image whose `/readyz` always fails. Watch ECS refuse to shift traffic, then roll back.
3. **Security group mistake:** block the API's access to RDS. Read the readiness failure and fix it.
4. **Drift:** change something in the AWS console, run `terraform plan`, see the drift, decide whether to import or revert.
5. **WebSocket timeout:** set the ALB idle timeout to 20 s and watch sockets drop; explain why heartbeats + 120 s fix it.
6. **Destroy and rebuild:** `terraform destroy`, then `apply` + deploy again from scratch. Time it — this is your
   reproducibility evidence.

---

## Explain-back quiz

1. Draw the AWS architecture: internet → Route 53 → ALB → ECS tasks → RDS/Redis/S3. Which parts are in private subnets, and why?
2. Why does a private subnet need a NAT gateway (or VPC endpoints) to reach the Gemini API?
3. What is Terraform state, and why must it be stored remotely with locking?
4. How does GitHub Actions deploy to AWS without storing AWS access keys?
5. Why run migrations as a one-off task *before* updating services? What is expand-and-contract?
6. How does the ALB route `/ws/*` traffic, and why don't we need sticky sessions?
7. What does least privilege look like for the api vs worker task roles?
8. Which resources cost money while idle, and how did you control cost?
9. How would you add CloudFront and autoscaling next? (Preview of the deep-dive appendix.)
10. Explain the entire system end to end, from a buyer typing a search to receiving a chat reply.

---

## Sprint review demo script (final)
Live HTTPS URL: register (SES-verified address) → listing with photos → assistant search → offer → chat across two
browsers. Show the deploy workflow run, the Terraform plan, CloudWatch logs, and an alarm. Show the evidence index and
final resume bullets with measured numbers. Then `terraform destroy`.

## Exit criteria
- [ ] All Week 8 tickets Done; **`v1.0.0`** tagged
- [ ] Deploy log, smoke test output, teardown record in `evidence/`
- [ ] Final retro and whole-system explain-back complete
