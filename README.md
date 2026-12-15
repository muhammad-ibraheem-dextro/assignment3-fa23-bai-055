# Assignment Submission Portal — Jenkins CI Pipeline (FA23-BAI-055)

**Student Name:** Muhammad Ibraheem  
**Registration Number:** FA23-BAI-055  
**Course:** CSC418 — DevOps for Cloud Computing  
**Assignment:** Assignment No. 3 — Jenkins Pipeline Automation and Controller-Agent Architecture

---

## Project Overview

This repository contains the Assignment Submission Portal web application, its automated `pytest` test suite, a local Flask report receiver, a Docker-based Jenkins Controller–Agent setup, and a declarative `Jenkinsfile` that automates building, testing, archiving artifacts, and delivering JSON test reports on every push to GitHub.

### Project Structure

```text
.
├── app.py                     # Flask Assignment Submission Portal
├── templates/index.html       # Portal UI form and saved submissions table
├── tests/test_portal.py       # Automated pytest test cases
├── generate_report.py         # Converts pytest JUnit XML results into JSON report
├── report_receiver.py         # Local Flask report receiver (binds 0.0.0.0:5001)
├── requirements.txt           # Python dependencies
├── Jenkinsfile                # 7-stage declarative CI pipeline
└── docker/
    ├── Dockerfile.agent       # Custom Jenkins inbound agent with Python 3 & curl
    └── docker-compose.yml     # Controller & Agent containers, volumes, network, limits
```

---

## Resource Naming Convention (`fa23-bai-055`)

| Component | Name |
| --- | --- |
| Jenkins Controller Container | `fa23-bai-055-jenkins-controller` |
| Jenkins Agent Container | `fa23-bai-055-jenkins-agent` |
| Jenkins Agent Node Name | `fa23-bai-055-linux` |
| Jenkins Agent Label | `fa23-bai-055-linux` |
| Jenkins Pipeline Job | `fa23-bai-055-assignment-pipeline` |
| Controller Volume | `fa23-bai-055-jenkins-home` |
| Agent Workspace Volume | `fa23-bai-055-agent-workspace` |
| Docker Network | `fa23-bai-055-jenkins-network` |

---

## 1. Running the Portal and Tests Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run the Assignment Submission Portal (http://localhost:5000)
python app.py

# Run automated tests
pytest -v tests/
```

---

## 2. Starting the Local Report Receiver

Start the Flask report receiver on your host machine **outside Docker** before triggering any Jenkins build:

```powershell
python report_receiver.py
```

It binds to `0.0.0.0:5001` and accepts JSON reports at `POST /report` (accessed from the Jenkins Agent container via `http://host.docker.internal:5001/report`). Received reports are saved in `received_reports/`.

---

## 3. Setting Up Jenkins Controller and Agent with Docker

1. Start the Jenkins Controller container first:
   ```powershell
   cd docker
   docker compose up -d jenkins-controller
   ```
2. Open `http://localhost:8080`, unlock Jenkins using the initial admin password:
   ```powershell
   docker exec fa23-bai-055-jenkins-controller cat /var/jenkins_home/secrets/initialAdminPassword
   ```
3. Install the suggested plugins and create the admin user.
4. Set Built-In Node executors to **0**:
   - Go to **Manage Jenkins -> Nodes -> Built-In Node -> Configure**
   - Set **Number of executors** to `0` and save.
5. Create the Jenkins Agent node:
   - Go to **Manage Jenkins -> Nodes -> New Node**
   - Node name: `fa23-bai-055-linux` (Permanent Agent)
   - Number of executors: `1` (or `2`)
   - Remote root directory: `/home/jenkins/agent`
   - Labels: `fa23-bai-055-linux`
   - Launch method: **Launch agent by connecting it to the controller**
   - Save and copy the generated agent secret.
6. Create `docker/.env` with the secret and start the Agent container:
   ```powershell
   "JENKINS_AGENT_SECRET=<copied-secret>" | Out-File -Encoding ascii .env
   docker compose up -d --build jenkins-agent
   ```
7. Verify both containers and resource limits:
   ```powershell
   docker ps
   docker stats --no-stream
   ```

---

## 4. Configuring the Jenkins Pipeline Job

1. Click **New Item**, enter `fa23-bai-055-assignment-pipeline`, choose **Pipeline**, and click **OK**.
2. Under **Build Triggers**, enable **Poll SCM** with schedule `* * * * *`.
3. Under **Pipeline**, choose **Pipeline script from SCM**, select **Git**, enter this repository URL, set the branch specifier to `*/main` (or `*/master`), and keep Script Path as `Jenkinsfile`.
4. Save the job. Every GitHub push now triggers the 7-stage pipeline automatically on `fa23-bai-055-linux`:
   - **Checkout** -> **Environment Check** -> **Install Dependencies** -> **Test** -> **Generate Report** -> **Archive Artifacts** -> **Send Report**
