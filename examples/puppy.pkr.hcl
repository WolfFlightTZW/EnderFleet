packer {
  required_plugins {
    qemu = {
      source = "github.com/hashicorp/qemu"
      version = "= 1.1.8"
    }
  }
}
variable "base_image" { type = string }
variable "base_sha256" { type = string }
variable "kernel" { type = string }
variable "initrd" { type = string }
variable "private_key" { type = string }
variable "accelerator" { type = string }
variable "cpu_model" { type = string }
variable "firmware_dir" { type = string }
variable "firmware" { type = string }
variable "host_port" { type = number }
source "qemu" "puppy" {
  iso_url = var.base_image
  iso_checksum = "sha256:${var.base_sha256}"
  disk_image = true
  skip_resize_disk = true
  format = "qcow2"
  skip_compaction = true
  output_directory = "output-puppy"
  vm_name = "puppy.qcow2"
  accelerator = var.accelerator
  cpu_model = var.cpu_model
  cpus = 1
  memory = 1536
  headless = true
  vnc_bind_address = "127.0.0.1"
  net_device = "virtio-net"
  disk_interface = "ide"
  ssh_username = "root"
  ssh_private_key_file = var.private_key
  ssh_disable_agent_forwarding = true
  host_port_min = var.host_port
  host_port_max = var.host_port
  ssh_timeout = "5m"
  qemuargs = [
    ["-L", var.firmware_dir], ["-bios", var.firmware],
    ["-netdev", "user,id=user.0,hostfwd=tcp:127.0.0.1:{{ .SSHHostPort }}-:22"],
    ["-kernel", var.kernel], ["-initrd", var.initrd],
    ["-append", "pmedia=atahd pfix=nox console=ttyS0"]
  ]
  shutdown_command = "/sbin/poweroff"
  shutdown_timeout = "2m"
}
build {
  sources = ["source.qemu.puppy"]
  provisioner "shell" {
    inline = ["test -s /etc/keymap", "ip -4 addr show dev eth0 | grep -q 'inet '",
      "test -x /usr/sbin/sshd", "/usr/sbin/sshd -t -f /etc/ssh/sshd_config.ef", "python3 --version"]
  }
}
