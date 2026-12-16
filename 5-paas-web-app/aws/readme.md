### AWS Elastic Beanstalk - Deploy a Python (Flask) web app

This is the AWS version of the [Azure App Service task](../readme.md).

**Important**: This guide uses **Europe (Stockholm)** (`eu-north-1`) as the default region. Elastic Beanstalk itself is free; you pay only for the resources it creates, which stay within the Free Tier here. Delete all resources at the end of the task.

In this exercise, you will deploy a small Python web app to a Platform as a Service (PaaS). In exercises 2-4 you created and configured virtual machines yourself (IaaS). With PaaS you only give AWS your code: it creates the servers, installs Python and your packages, starts the app and gives it an address.

AWS Elastic Beanstalk deploys the code from the terminal, like `az webapp deploy`, onto an EC2 virtual machine that it creates and manages for you. You can still see that virtual machine in the EC2 Console.

The app is the same Flask sample as in the Azure version:
- `app.py` - the Flask app with two pages: `/` shows a form, `/hello` greets the name sent from the form
- `templates/` - the HTML pages (Jinja templates)
- `static/` - Bootstrap CSS, images and the favicon
- `requirements.txt` - the Python packages: Flask and gunicorn (the production web server that runs the app)

| Azure App Service | Elastic Beanstalk |
|-------------------|-------------------|
| App Service plan (F1) | EC2 instance (t3.micro) |
| Web App | Elastic Beanstalk application + environment |
| `az webapp create` + `az webapp deploy` | `eb init` + `eb create` |
| Redeploy with `az webapp deploy` | `eb deploy` |
| Startup command (gunicorn, detected automatically) | `Procfile` |
| `https://<app-name>.azurewebsites.net` | `http://<env-name>.<id>.<region>.elasticbeanstalk.com` (HTTP only) |
| `az webapp log tail` | `eb logs` |
| Resource group | `eb terminate` |
| Free Tier (F1) | **Yes** - one t3.micro, no load balancer |

### Key concepts

- **Build on deployment** - Elastic Beanstalk detects the Python app and installs `requirements.txt`, but unlike App Service it needs to be told how to start it: it reads `Procfile`
- **Elastic Beanstalk application and environment** - the application holds the uploaded versions of your code; an environment runs one version on EC2 virtual machines (here a single one, without a load balancer) behind an nginx proxy

### Tested environments
Ubuntu 26.04
Python 3.10+
AWS CloudShell (Bash and PowerShell)

### Steps

1. Run the app locally (optional, needs Python 3.10+)

   On **macOS/Linux**:
   ```bash
   cd 5-paas-web-app
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   flask run
   ```
   On **Windows** (PowerShell):
   ```powershell
   cd 5-paas-web-app
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   flask run
   ```
   Open http://127.0.0.1:5000 in the browser, enter your name and click "Say Hello". Stop the app with `Ctrl+C`
2. Issue the following commands in **AWS CloudShell** (the terminal icon in the AWS Console's top bar). Apart from the `PATH` sub-step, the commands are the same in Bash and PowerShell (start PowerShell by typing `pwsh`)
   1. Install the Elastic Beanstalk CLI
   ```bash
   pip3 install --user awsebcli
   ```
   2. Add the folder with the `eb` command to the `PATH`

   Bash:
   ```bash
   export PATH=$PATH:~/.local/bin
   ```
   PowerShell:
   ```powershell
   $env:PATH += ":$HOME/.local/bin"
   ```
   3. Download the course repository and copy the Flask app to a new folder. The copy is outside git on purpose: inside a git repository `eb deploy` uploads the last commit instead of the files you changed
   ```bash
   git clone --depth 1 https://github.com/lsawicki-cdv/course-iot-cloud-computing.git
   ```
   ```bash
   cp -r course-iot-cloud-computing/5-paas-web-app ~/flask-webapp
   ```
   ```bash
   cd ~/flask-webapp
   ```
   4. Create a `Procfile`, which tells Elastic Beanstalk how to start the app (gunicorn listens on port 8000, where Elastic Beanstalk's nginx proxy expects it)
   ```bash
   echo "web: gunicorn app:app" > Procfile
   ```
   5. Create the Elastic Beanstalk application for Python 3.11 (change the region if needed)
   ```bash
   eb init flask-webapp --platform python-3.11 --region eu-north-1
   ```
   6. Create an environment and deploy the app. `--single` creates one virtual machine without a load balancer, which keeps it in the Free Tier. `PYTHONUNBUFFERED=1` makes Python write the `print` messages to the log straight away, instead of keeping them in a buffer. It takes about 5 minutes
   ```bash
   eb create flask-webapp-env --single --instance_type t3.micro --envvars PYTHONUNBUFFERED=1
   ```
   7. Show the environment's status. The `CNAME` line is the app's address
   ```bash
   eb status
   ```
3. Open `http://<CNAME>` in the browser, enter your name and click "Say Hello"
4. Show the app's logs. The `print` messages from `app.py` are in `web.stdout.log`
   ```bash
   eb logs
   ```
5. Change the app: edit the `<h1>` text in `templates/index.html` (e.g. `Welcome to AWS Elastic Beanstalk`) and redeploy it
   ```bash
   nano templates/index.html
   ```
   ```bash
   eb deploy
   ```
6. Refresh the page in the browser
7. Explore the environment in the AWS Console (Elastic Beanstalk → Environments → `flask-webapp-env`)
   1. Overview: the health, the platform (Python 3.11 on Amazon Linux 2023) and the running version
   2. Events: what `eb create` and `eb deploy` did, step by step
   3. Configuration → Capacity: the "Single instance" environment type and the t3.micro instance type
   4. EC2 → Instances: the virtual machine Elastic Beanstalk created for you
   5. Applications → `flask-webapp` → Application versions: every version you deployed
8. Delete the environment and the application (it takes a few minutes)
   ```bash
   eb terminate flask-webapp-env --all --force
   ```
   Elastic Beanstalk keeps the uploaded app versions in an S3 bucket named `elasticbeanstalk-eu-north-1-<account-id>`. They take little space, but you can delete the bucket in the S3 Console: empty it first, then delete its bucket policy (Permissions → Bucket policy → Delete), because the policy blocks deleting the bucket.

The sample app comes from [Azure-Samples/msdocs-python-flask-webapp-quickstart](https://github.com/Azure-Samples/msdocs-python-flask-webapp-quickstart) (MIT license, see `LICENSE.md`).
