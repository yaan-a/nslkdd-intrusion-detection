# Deploying to AWS EC2

## 1. Launch the instance

In the AWS console, choose a region, then **EC2 > Launch instance**:

| Setting | Value |
| --- | --- |
| Name | `nslkdd-platform` |
| Image | Ubuntu Server 24.04 LTS, 64-bit (x86) |
| Instance type | One marked "Free tier eligible". `t3.small` (2 GiB) was used; the running stack needs about 360 MB plus the operating system |
| Key pair | Create one (ED25519, `.pem`). Keep the file private and never commit it |
| Storage | 20 GB gp3 |

Create a security group with only these inbound rules:

| Type | Port | Source | Why |
| --- | --- | --- | --- |
| SSH | 22 | My IP | Administration |
| HTTP | 80 | 0.0.0.0/0 | The website and, through it, `/api` |

Ports 8080 (PHP), 5000 (models) and 3306 (database) stay closed. nginx forwards
`/api` to PHP inside the Docker network.

## 2. Install and start

Connect with the key, then run the setup script:

```bash
ssh -i nslkdd-key.pem ubuntu@<PUBLIC_IP>

curl -fsSL https://raw.githubusercontent.com/yaan-a/nslkdd-intrusion-detection/main/deploy/ec2-setup.sh | bash
```

The script installs Docker Engine and the Compose plugin, adds swap, creates
`.env` with a random database password, builds and starts the stack, and runs
the smoke test. To deploy another branch, use `... | BRANCH=develop bash`.

## 3. Check it from your own computer

```bash
bash scripts/smoke_test.sh http://<PUBLIC_IP>
```

Then open `http://<PUBLIC_IP>` in a browser.

## 4. Run Ansible on the instance

```bash
cd ~/nslkdd-intrusion-detection
sudo bash ansible/run.sh     # installs the packages
sudo bash ansible/run.sh     # changed=0
```

## 5. Evidence to collect

- The instance summary page: instance type, image and public IP
- The security group's inbound rules
- The website in a browser with the public IP visible, showing a prediction
- `http://<PUBLIC_IP>/api/health` in a browser
- The output of `sudo docker compose ps` and of both Ansible runs

## 6. Optional: deploy automatically from GitHub

After the E2E tests pass on `main`, the `deploy-ec2` job copies the tested
images to the instance. It stays off until you add these under **Settings >
Secrets and variables > Actions**:

| Kind | Name | Value |
| --- | --- | --- |
| Variable | `EC2_HOST` | The public IP. Use an Elastic IP so that it does not change |
| Secret | `EC2_SSH_KEY` | Contents of a private key accepted by the instance |
| Secret | `EC2_KNOWN_HOSTS` | Output of `ssh-keyscan <PUBLIC_IP>` |

GitHub's runners have no fixed address, so this job needs SSH open to
`0.0.0.0/0`. Ubuntu on EC2 accepts keys only, not passwords, but "My IP" is
stricter. Keep "My IP" if you deploy by hand.

## Costs

A running instance, its disk and its public IPv4 address all use credits or
cost money. Set a billing alert, and stop or terminate the instance when the
assessment is over.
