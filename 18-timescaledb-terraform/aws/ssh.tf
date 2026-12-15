# The key pair (note: Terraform keeps the private key in its state file too)
resource "tls_private_key" "ssh" {
  algorithm = "RSA"
  rsa_bits  = 4096
}

# Save the private key, readable only by you (ssh refuses keys that others can read)
resource "local_sensitive_file" "private_key" {
  content         = tls_private_key.ssh.private_key_openssh
  filename        = "${path.module}/ssh-key.pem"
  file_permission = "0600"
}
