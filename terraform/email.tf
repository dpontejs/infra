# Each newsletter's sender mailbox (<sender>@<domain>, `sender` in the Geral's teams.toml) also
# receives: readers' replies and the e-mail that confirms its Google account (the avatar in
# Gmail) are forwarded to the owner. Sending needs none of this: Resend sends for the domain.
# The mailboxes made before this file (almirante, porco, timbu...) were routed by hand in the
# dashboard; they move here when imported (terraform import).
resource "cloudflare_email_routing_rule" "newsletter" {
  for_each = toset(var.newsletter_mailboxes)

  zone_id = data.cloudflare_zone.main.id
  name    = "Geral: ${each.key}@ (Managed by Terraform)"
  enabled = true
  matchers = [{
    type  = "literal"
    field = "to"
    value = "${each.key}@${var.domain}"
  }]
  actions = [{
    type  = "forward"
    value = [var.email_forward_to]
  }]
}
