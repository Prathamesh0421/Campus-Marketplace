# Appendix — Cloud Deep Dive (optional, after the break)

Week 8 deploys one lean AWS environment. These follow-on modules take the cloud learning deeper. Each one is
1–3 days at a relaxed pace and should follow the same SDLC (tickets, design doc or ADR, PRs, break-it, postmortem).

| # | Module | What you build | What you learn |
|---|---|---|---|
| 1 | CloudFront | Serve the React build from S3 via CloudFront (origin access control); media variants via CloudFront signed URLs | CDNs, caching headers, cache invalidation, edge TLS |
| 2 | Autoscaling | ECS service autoscaling on CPU and ALB request count; workers on queue depth (custom metric) | Target tracking, cooldowns, scaling WebSocket servers |
| 3 | Environments | `staging` and `prod` via Terraform workspaces or separate env folders; promotion pipeline | Environment parity, promotion vs rebuild, approvals |
| 4 | Observability | CloudWatch dashboards, X-Ray or OpenTelemetry traces, log insights queries, SLOs + error budgets | Distributed tracing, SLO thinking |
| 5 | Resilience | Multi-AZ RDS, Redis replication group, failover drills | High availability vs cost |
| 6 | Security | AWS WAF on the ALB, VPC endpoints instead of NAT, GuardDuty, Security Hub findings | Defense in depth, cost/security trade-offs |
| 7 | Deployments | Blue/green with CodeDeploy for ECS, or canary via weighted target groups | Safe releases, automated rollback |
| 8 | Cost engineering | Cost Explorer review, rightsizing, Fargate Spot for workers, scheduled scale-to-zero | FinOps basics |
| 9 | Alternative cloud | Re-deploy on GCP (Cloud Run, Cloud SQL, Memorystore) with Terraform | Portable architecture, comparing providers |
| 10 | Kubernetes | Run the same images on a local kind/minikube cluster, then EKS or GKE | Container orchestration concepts |

Suggested order: 1 → 2 → 4 → 3 → 6 → 7 → 5 → 8 → (9 or 10).
