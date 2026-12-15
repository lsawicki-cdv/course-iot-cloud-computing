output "instance_id" {
  description = "ID of the VM"
  value       = aws_instance.timescaledb_vm.id
}

output "vm_public_ip" {
  description = "Public IP address of the VM"
  value       = aws_instance.timescaledb_vm.public_ip
}

output "ssh_command" {
  description = "SSH command to connect to the VM"
  value       = "ssh -i ssh-key.pem ubuntu@${aws_instance.timescaledb_vm.public_ip}"
}

output "api_url" {
  description = "API endpoint URL"
  value       = "http://${aws_instance.timescaledb_vm.public_ip}:5000"
}

output "pgadmin_url" {
  description = "pgAdmin web interface URL"
  value       = "http://${aws_instance.timescaledb_vm.public_ip}:5050"
}

output "connection_instructions" {
  description = "Instructions for connecting to the VM and services"
  value       = <<-EOT

  ========================================
  TimescaleDB VM Deployed Successfully!
  ========================================

  SSH Connection:
    ssh -i ssh-key.pem ubuntu@${aws_instance.timescaledb_vm.public_ip}

  After connecting, wait for the first-boot script, then reconnect:
    cloud-init status --wait
    exit
    ssh -i ssh-key.pem ubuntu@${aws_instance.timescaledb_vm.public_ip}

  Then run (the data load takes about 30 minutes; Step 5 of the readme runs it in the background):
    git clone --depth 1 https://github.com/lsawicki-cdv/course-iot-cloud-computing.git
    cd course-iot-cloud-computing/18-timescaledb-terraform
    docker compose up -d
    python3 init_database.py
    python3 generate_data.py --days 30 --sensors 10 --interval 60
    python3 refresh_aggregates.py

  API Endpoints:
    http://${aws_instance.timescaledb_vm.public_ip}:5000/api/sensors
    http://${aws_instance.timescaledb_vm.public_ip}:5000/api/sensors/sensor_001/current

  pgAdmin Web Interface:
    http://${aws_instance.timescaledb_vm.public_ip}:5050

  Database Connection (CLI):
    docker exec -it timescaledb psql -U postgres -d iotdata

  EOT
}
