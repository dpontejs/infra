# cluster

What runs in the `dponte` namespace of the shared k3s cluster. Flux applies `k8s/` from this branch:
a commit here is a deploy, reverting it is a rollback. Terraform, Ansible and the VPS stacks live in
[`main`](https://github.com/dpontejs/infra).

- Images are pinned by commit (`sha-<commit>`), never `:main`: Flux only acts when a file changes.
- Secrets are never committed: they are created in the cluster by hand.
- Check before pushing: `kubectl kustomize k8s | kubectl apply --dry-run=server -f -`.
