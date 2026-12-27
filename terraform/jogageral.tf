# The Geral's own domain, bought at Registro.br and delegated to Cloudflare: the apex and www go
# straight to the cluster (DNS only, as in dns.tf, so cert-manager can answer Let's Encrypt).
# Mail keeps leaving from var.domain.
data "cloudflare_zone" "geral" {
  filter = {
    name = var.geral_domain
  }
}

resource "cloudflare_dns_record" "geral" {
  for_each = toset([var.geral_domain, "www.${var.geral_domain}"])

  zone_id = data.cloudflare_zone.geral.id
  name    = each.key
  type    = "A"
  content = var.cluster_ipv4
  ttl     = 300
  proxied = false
  comment = "Managed by Terraform (infra)"
}
