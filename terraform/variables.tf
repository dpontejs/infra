variable "admin_cidrs" {
  description = "CIDRs allowed to reach SSH (port 22), e.g. your home IP as x.x.x.x/32."
  type        = list(string)

  validation {
    condition     = length(var.admin_cidrs) > 0
    error_message = "admin_cidrs must have at least one CIDR, otherwise SSH is unreachable."
  }

  validation {
    condition     = alltrue([for cidr in var.admin_cidrs : !contains(["0.0.0.0/0", "::/0"], cidr)])
    error_message = "SSH must not be open to the whole internet; use specific CIDRs."
  }
}

variable "ssh_public_key_path" {
  description = "Path to the public SSH key installed on the server."
  type        = string
  default     = "~/.ssh/hetzner_vps.pub"
}

variable "server_name" {
  description = "Server hostname."
  type        = string
  default     = "vps-01"
}

variable "server_type" {
  description = "Hetzner server type (cx23 = 2 vCPU, 4 GB RAM, 40 GB disk)."
  type        = string
  default     = "cx23"
}

variable "location" {
  description = "Hetzner location (nbg1 = Nuremberg)."
  type        = string
  default     = "nbg1"
}

variable "image" {
  description = "OS image."
  type        = string
  default     = "ubuntu-24.04"
}

variable "domain" {
  description = "Domain managed in Cloudflare."
  type        = string
  default     = "diegoponte.dev"
}

variable "geral_domain" {
  description = "The Geral's own domain, in its own Cloudflare zone."
  type        = string
  default     = "jogageral.com.br"
}

variable "ipv4_only_subdomains" {
  description = "Subdomains without an AAAA record. The admin panels: the admin's home IPv6 prefix changes almost daily, the IPv4 doesn't, so ADMIN_CIDRS only has to trust the IPv4."
  type        = list(string)
  default     = ["status", "monitor", "deploys"]
}

variable "subdomains" {
  description = "Subdomains that point to the server, besides the apex (the domain itself)."
  type        = list(string)
  default     = ["www", "status", "rag", "mlflow", "flamengo", "urubunews", "edutoria", "today", "geral", "hachibu", "mandacaru", "monitor", "deploys", "overleaf"]

  validation {
    condition     = alltrue([for s in var.subdomains : can(regex("^[a-z0-9]([a-z0-9-]*[a-z0-9])?$", s))])
    error_message = "Subdomains must be lowercase DNS labels (letters, digits and hyphens)."
  }
}

variable "cluster_hostnames" {
  description = "Hostnames (\"@\" = the apex) already served by the shared k3s cluster instead of the VPS. They get no AAAA record: the cluster entrance is IPv4 only."
  type        = list(string)
  default     = ["@", "www", "mandacaru", "today", "hachibu", "geral", "urubunews", "flamengo", "status"]

  validation {
    condition     = alltrue([for h in var.cluster_hostnames : contains(concat(["@"], var.subdomains), h)])
    error_message = "Every cluster hostname must be \"@\" or listed in subdomains."
  }
}

variable "cluster_ipv4" {
  description = "Public entrance (Traefik) of the shared cluster."
  type        = string
  default     = "163.176.105.242"
}

variable "newsletter_mailboxes" {
  description = "Geral newsletter sender mailboxes (before the @) routed by Terraform to email_forward_to."
  type        = list(string)
  default     = ["esquadrao"]
}

variable "email_forward_to" {
  description = "Where the newsletter mailboxes forward to: a destination address already verified in Cloudflare Email Routing. Kept in terraform.tfvars (the repo is public)."
  type        = string
  sensitive   = true
}
