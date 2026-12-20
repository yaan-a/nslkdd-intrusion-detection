# NSL-KDD Intrusion Detection Platform

A research model for network intrusion detection, packaged as a multi-service
web application with a PHP backend, an Angular frontend and a Python inference
service, and delivered through separate CI pipelines, Docker Compose, AWS EC2
and Ansible.

**Author:** Ayaan Qazi (231980), BSSE-7B, Department of Creative Technologies, Air University

| Pipeline | Status |
| --- | --- |
| [PHP backend CI](.github/workflows/backend-ci.yml) | [![PHP backend CI](https://github.com/yaan-a/nslkdd-intrusion-detection/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/yaan-a/nslkdd-intrusion-detection/actions/workflows/backend-ci.yml) |
| [Frontend CI](.github/workflows/frontend-ci.yml) | [![Frontend CI](https://github.com/yaan-a/nslkdd-intrusion-detection/actions/workflows/frontend-ci.yml/badge.svg)](https://github.com/yaan-a/nslkdd-intrusion-detection/actions/workflows/frontend-ci.yml) |
| [Integration and E2E quality gate](.github/workflows/integration-e2e.yml) | [![Integration and E2E](https://github.com/yaan-a/nslkdd-intrusion-detection/actions/workflows/integration-e2e.yml/badge.svg)](https://github.com/yaan-a/nslkdd-intrusion-detection/actions/workflows/integration-e2e.yml) |

1. [Research contribution and dataset](#1-research-contribution-and-dataset)
2. [Architecture](#2-architecture)
3. [Running the platform](#3-running-the-platform)
4. [CI/CD pipelines](#4-cicd-pipelines)
5. [AWS EC2 and Ansible](#5-aws-ec2-and-ansible)
6. [Manuscript](#6-manuscript)
7. [Limitations](#7-limitations) and [credits](#citation-and-credits)

## 1. Research contribution and dataset

**Title.** Beyond Binary Detection on NSL-KDD: A Replication with Attack-Family
Classification and Advisory Response Guidance.

**Problem.** Intrusion detectors tested on NSL-KDD often report over 99%
accuracy. That is usually measured on a random split, where the same attack
types appear in training and testing. It says little about new attacks, and an
"attack" label alone does not tell an analyst what to do.

**Baseline paper.** Antony et al., "Machine learning-based intrusion detection
framework using NSL-KDD dataset", _Discover Artificial Intelligence_ 6, 953
(2026), [10.1007/s44163-026-01930-9](https://doi.org/10.1007/s44163-026-01930-9).

**Contribution beyond the baseline**

- A stacking ensemble (Random Forest, Decision Tree, KNN and Bernoulli Naive
  Bayes, combined by Logistic Regression).
- Evaluation on the official train/test split, broken down by attack family and
  by whether the attack type was seen in training.
- A second model that names the attack family: normal, DoS, Probe, R2L or U2R.
- Cited guidance with every prediction ("act now" and "prevent in future").
  The system never blocks traffic.

**Dataset.** NSL-KDD: 125,973 training and 22,544 test records, 41 features.
The files, data dictionary and preprocessing scripts are in
[`dataset/`](dataset/README.md).

**Results** (%)

| Model and protocol | Accuracy | Precision | Recall | F1 | ROC-AUC |
| --- | --- | --- | --- | --- | --- |
| Stacking, random 80:20 split (as in the paper) | 99.59 | 99.70 | 99.44 | 99.57 | 0.9999 |
| Random Forest, same split | 99.59 | 99.73 | 99.41 | 99.57 | 0.9999 |
| Stacking, official split (the deployed model) | 78.35 | 96.72 | 64.15 | 77.14 | 0.9742 |

The family model reaches 73.9% accuracy and 48.0% macro-F1 on the official
split. It recognises DoS and Probe types it was trained on and almost never
recognises R2L or U2R. All result tables, training commands and the guidance
format are in [`research/README.md`](research/README.md).

## 2. Architecture

```mermaid
flowchart LR
    B[Browser] -->|HTTP| N
    subgraph net["Docker bridge network: nslkdd-net"]
        N["frontend<br/>Angular + nginx"] -->|"/api/*"| P["backend-php<br/>PHP 8.4, Slim, Apache"]
        P -->|SQL| D[("db<br/>MariaDB 11.4")]
        P -->|"JSON: /predict"| M["ml-service<br/>Flask + scikit-learn"]
    end
```

| Service | Responsibility | Published port |
| --- | --- | --- |
| `frontend` | The Angular interface; nginx forwards `/api/*` to PHP | 4200 (80 on EC2) |
| `backend-php` | Accounts and sessions, record catalogue, saved predictions, calls to the models | 8080 (localhost only on EC2) |
| `ml-service` | Loads both research models and validates the 34 inputs | none |
| `db` | Users, session tokens, catalogue and predictions | none |

The browser normally calls `/api` on the same address as the page, and nginx
forwards it to PHP. The PHP API also supports direct cross-origin calls from
the origins listed in `CORS_ALLOWED_ORIGINS`. The E2E tests check both paths.

**PHP API**

| Method and path | Sign-in | Purpose |
| --- | --- | --- |
| `GET /api/health` | no | Status of the API, database and models |
| `POST /api/auth/register`, `/login`, `/logout` | no | Account and session token |
| `GET /api/auth/me` | yes | The signed-in user |
| `GET /api/schema` | no | The 34 model inputs and their limits |
| `GET /api/records?family=&search=&page=` | no | Catalogue of 200 real test records |
| `GET /api/records/{id}` | no | One record with its features and true label |
| `POST /api/predictions` | yes | Classify `{"record_id": 41}` or `{"features": {...}}` and save the result |
| `GET /api/predictions`, `/api/predictions/{id}` | yes | The user's own saved results |

Passwords are stored as bcrypt hashes and session tokens as SHA-256 hashes.

**Repository layout**

```text
backend-php/         PHP REST API (Composer, PHPStan, PHPUnit, Dockerfile)
ml-service/          Flask inference service and the trained models
frontend/            Angular interface (ESLint, unit tests, Dockerfile)
dataset/             NSL-KDD CSV files, data dictionary, preprocessing scripts
research/            Training and evaluation code, results
e2e/                 Playwright integration and E2E tests
ansible/             Inventory and monitoring playbook
deploy/              EC2 setup script and guide
paper/               LaTeX manuscript and compiled PDF
.github/workflows/   CI/CD pipelines
compose.yaml         All services; .env.example documents the settings
```

| Catalogue | Prediction through PHP and the research models |
| --- | --- |
| ![Record catalogue](docs/screenshots/catalogue.png) | ![Classified record](docs/screenshots/record-result.png) |

## 3. Running the platform

### Docker Compose

You need Docker only. From the repository root:

```bash
cp .env.example .env          # then set DB_PASSWORD, e.g. to the output of: openssl rand -hex 24
docker compose up -d --build --wait
docker compose ps
bash scripts/smoke_test.sh    # optional check: page, API, database, models
```

Open <http://localhost:4200>. To stop, run `docker compose down`; add `-v` to
delete the database too.

| Variable | Default | Meaning |
| --- | --- | --- |
| `APP_VERSION` | `v1.0.0` | Image tag; every build is also tagged `latest` |
| `FRONTEND_PORT`, `BACKEND_PORT` | `4200`, `8080` | Ports on the host |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | see file | Database connection. Change the password before the first start |
| `ML_SERVICE_URL` | `http://ml-service:5000` | Where PHP finds the models |
| `ML_MODEL_PATH`, `ML_FAMILY_MODEL_PATH` | in the image | Model files |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:4200,...` | Origins allowed to call PHP directly |
| `API_URL` | `/api` | API address used by the browser |
| `TOKEN_TTL_HOURS` | `24` | How long a sign-in lasts |

### Developing one service

Keep the stack running and work on one part:

```bash
# Frontend with live reload; stop the container first to free port 4200
docker compose stop frontend
cd frontend && npm ci && npm start

# PHP checks without installing PHP (in Git Bash, put MSYS_NO_PATHCONV=1 before docker)
docker run --rm -v "$PWD/backend-php:/app" -w /app composer:2 sh -c "composer install && composer check"

# Inference service tests (Python 3.12)
pip install -r ml-service/requirements-dev.txt && python -m pytest ml-service/tests

# E2E tests against the running stack
cd e2e && npm ci && npx playwright install chromium && npm test
```

## 4. CI/CD pipelines

| Workflow | Runs when | What it does |
| --- | --- | --- |
| `backend-ci.yml` | `backend-php/` changes | Composer install, `php -l`, PHPStan level 6, PHPUnit (19 tests), vulnerability audit, archives the build |
| `frontend-ci.yml` | `frontend/` changes | `npm ci`, ESLint, TypeScript check, unit tests (6), production build, archives the bundle |
| `ml-ci.yml` | model, research or dataset changes | Verifies the dataset; 64 tests, including reproducing both confusion matrices on all 22,544 test records |
| `integration-e2e.yml` | every push or pull request to `main` or `develop` | Starts all containers, runs 7 integration and E2E tests, runs Ansible twice and requires no changes the second time |

The backend and frontend workflows are separate files with separate path
filters, so a failure in one is never reported on the other.

**Quality gate.** The deployment jobs (EC2 and GitHub Pages) declare
`needs: e2e`, so GitHub does not start them when an E2E check fails. Pull
requests are tested but never deployed. EC2 receives the exact images that
passed the tests.

**Branches.** `feature/*` branches are merged into `develop` by pull request,
and `develop` into `main`. Only `main` deploys.

| Backend CI | Frontend CI | Integration and E2E |
| --- | --- | --- |
| ![Backend CI passed](docs/screenshots/ci-backend.png) | ![Frontend CI passed](docs/screenshots/ci-frontend.png) | ![E2E gate passed](docs/screenshots/ci-e2e.png) |

## 5. AWS EC2 and Ansible

### EC2

**Live:** <http://13.239.41.50>. Plain HTTP, so use a throwaway password.
The setup steps are in [`deploy/README.md`](deploy/README.md).

| Item | Value |
| --- | --- |
| Region | `ap-southeast-2` (Sydney) |
| Instance | `t3.small`: 2 vCPU, 2 GiB memory, plus 3 GB swap |
| Image | Ubuntu Server 24.04 LTS (x86) |
| Storage | 20 GiB gp3 |
| Software | Docker Engine and the Compose plugin, installed by `deploy/ec2-setup.sh` |
| Build and start | 140 s for all three images and four containers |
| Memory in use | 824 MiB of 1.9 GiB, including the operating system |
| Inbound rules | 22/TCP from one administrator IPv4 address; 80/TCP from anywhere |

Checked from Pakistan against the public address:

- `scripts/smoke_test.sh http://13.239.41.50` passed: page, API, database and both models.
- 6 of the 7 E2E tests passed, the seventh being skipped: the cross-origin test needs
  port 8080, which is deliberately closed.
- Ports 8080, 5000, 3306 and 443 do not answer.
- Response times: health check median 393 ms; saved prediction median
  521 ms, 95th percentile 567 ms (50 requests). Locally a prediction takes
  125 ms, so most of the difference is the distance to Sydney.

| Instance | Security group |
| --- | --- |
| ![EC2 instance summary](docs/evidence/aws/ec2-instance-summary.png) | ![Inbound rules](docs/evidence/aws/ec2-security-group.png) |
| **Live prediction** | **Containers on EC2 and smoke test** |
| ![Prediction on the live site](docs/evidence/aws/live-prediction.png) | ![docker compose ps on EC2](docs/evidence/aws/ec2-compose-up-smoke-test.png) |

More: [instance details](docs/evidence/aws/ec2-instance-details.png),
[health check](docs/evidence/aws/live-api-health.png),
[catalogue in the browser](docs/evidence/aws/live-catalogue.png).

### Ansible

[`ansible/install_monitoring.yml`](ansible/install_monitoring.yml) installs and
verifies `htop`, `curl` and `net-tools` in all four containers, using the
`community.docker.docker` connection. With the stack running:

```bash
bash ansible/run.sh
```

The script runs Ansible in a container, so it also works on Windows. With
Ansible installed, use `cd ansible && ansible-playbook install_monitoring.yml`.

The first run installs the packages and the second changes nothing:

```text
PLAY RECAP (first run)                          PLAY RECAP (second run)
nslkdd-backend-php : ok=5 changed=1 failed=0    nslkdd-backend-php : ok=4 changed=0 failed=0
nslkdd-db          : ok=5 changed=1 failed=0    nslkdd-db          : ok=4 changed=0 failed=0
nslkdd-frontend    : ok=5 changed=1 failed=0    nslkdd-frontend    : ok=4 changed=0 failed=0
nslkdd-ml-service  : ok=5 changed=1 failed=0    nslkdd-ml-service  : ok=4 changed=0 failed=0
```

Full output locally: [first run](docs/evidence/ansible-run-1.txt),
[second run](docs/evidence/ansible-run-2.txt). The same result on EC2:
[first run](docs/evidence/aws/ec2-ansible-first-run.png),
[second run](docs/evidence/aws/ec2-ansible-second-run.png). Packages installed this way last
until a container is recreated, so run the playbook again after a deployment.

## 6. Manuscript

- Compiled paper: [`paper/Journal_Manuscript.pdf`](paper/Journal_Manuscript.pdf)
- LaTeX source: [`paper/main.tex`](paper/main.tex) and [`paper/references.bib`](paper/references.bib)
- Format: IEEE journal template (`IEEEtran`, `journal` option)

To edit it in Overleaf, upload `main.tex`, `references.bib` and `figures/`.

## 7. Limitations

NSL-KDD is an older benchmark and does not represent modern encrypted, cloud or
IoT traffic. These are benchmark results, not evidence of real-world
performance. The family model rarely recognises R2L and U2R attacks. The
guidance is a draft that no security practitioner has reviewed yet. The live
site uses plain HTTP, so do not reuse a real password there.

## Citation and credits

**Replicated paper.** A. Antony, S. Thaseen, A. Alashetty, B. Veronica,
S. Kumar, R. K. Khan, P. Geethanjali, S. Sharma and K. Sekhar, "Machine
learning-based intrusion detection framework using NSL-KDD dataset,"
_Discover Artificial Intelligence_, vol. 6, art. 953, 2026.
DOI: [10.1007/s44163-026-01930-9](https://doi.org/10.1007/s44163-026-01930-9).
Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
This repository re-implements the paper's method from its description. No text,
figures or tables are copied from it; values labelled "Paper accuracy" are
cited from the paper, and every other result was produced by this repository's
code. The stacking model, the official-protocol evaluation and everything in
the full-stack application are this project's additions, not the authors'
work.

**Dataset.** NSL-KDD, Canadian Institute for Cybersecurity, University of New
Brunswick (<https://www.unb.ca/cic/datasets/nsl.html>). The copies in `dataset/`
are redistributed under the dataset's terms, which allow redistribution
provided the dataset and the following paper are cited:

> M. Tavallaee, E. Bagheri, W. Lu and A. A. Ghorbani, "A Detailed Analysis of
> the KDD CUP 99 Data Set," _Proceedings of the 2009 IEEE Symposium on
> Computational Intelligence for Security and Defense Applications (CISDA)_,
> 2009. <https://ieeexplore.ieee.org/document/5356528>

NSL-KDD is derived from the KDD Cup 1999 data, which comes from the 1998 DARPA
Intrusion Detection Evaluation by MIT Lincoln Laboratory. The UNB page now
says the files are no longer downloadable there; the Kaggle mirror linked in
[`dataset/README.md`](dataset/README.md) is an alternative source.

## Contributors

- Original author: yaan-a
