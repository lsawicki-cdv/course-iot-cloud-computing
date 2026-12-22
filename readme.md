# IoT & Cloud Computing Course: Azure and AWS

## Course Overview
This course provides an in-depth understanding of IoT and Cloud Computing using Microsoft Azure, with an AWS option for selected exercises. It covers the fundamentals, architecture, and practical applications of cloud services in IoT solutions.

## Course Objectives
- Understand the basics of IoT and Cloud Computing.
- Docker and Azure Container Instances
- Learn about Azure IoT Hub and its components.
- Explore Azure services like Azure Functions, and Azure Cosmos DB.
- Store IoT data in relational (PostgreSQL) and NoSQL databases.
- Develop and deploy IoT solutions using Azure.
- Compare Azure services with their AWS counterparts.

## Prerequisites
- Basic knowledge of programming (Python).
- Familiarity with cloud computing concepts.

## Azure or AWS

Every exercise is written for **Azure**. Exercises that also have an **AWS** version keep it in an `aws/` subfolder (for example [2-iaas/aws](2-iaas/aws/readme.md)), linked at the top of the Azure readme. The AWS versions are written for a personal AWS account and use Free Tier eligible services where possible; an AWS Academy Learner Lab account also works, with the limits listed in [1-cloud-account/aws](1-cloud-account/aws/readme.md), which explains how to set up either one.

A [daily check](https://github.com/lsawicki-cdv/course-iot-cloud-computing/actions/workflows/cloud-api-check.yml) verifies the CLI commands, IaC and scripts of the exercises against the current Azure and AWS tools.

Exercises with an AWS version:
- 1 - Cloud account
- 2 - IaaS (Virtual Machine / EC2)
- 3 - IaaS scale set (Virtual Machine Scale Set / Auto Scaling group)
- 4 - Containers (Container Instances / ECS on Fargate)
- 5 - PaaS web app (App Service / Elastic Beanstalk)
- 6 - IoT over MQTT (IoT Hub / IoT Core)
- 7 - PostgreSQL database (Azure Database for PostgreSQL / Amazon RDS)
- 8 - Static website (Blob Storage / Amazon S3)
- 9 - NoSQL database (Cosmos DB / Amazon DynamoDB)
- 10 - Serverless functions and an AI agent (Azure Functions + Azure OpenAI in Foundry / AWS Lambda + Amazon Bedrock)
- 11 - Serverless IoT platform (IoT Hub + Stream Analytics + Cosmos DB + Functions / IoT Core + IoT rule + DynamoDB + Lambda + API Gateway)
- 12 - Infrastructure as Code for serverless functions (Bicep + Azure Functions / CloudFormation + AWS Lambda)
- 13 - Infrastructure as Code for IoT message routing (Bicep + IoT Hub + Blob Storage / CloudFormation + IoT Core rule + S3)
- 14 - Virtual machine with Terraform (Azure VM / Amazon EC2, with a shared Terraform module and cloud-init script)
- 15 - IoT message routing with Terraform (IoT Hub + Blob Storage / IoT Core rule + S3, with shared Terraform modules)
- 16 - IoT device certificates (IoT Hub X.509 / IoT Core, own certificate registered without a CA)
- 18 - TimescaleDB on a virtual machine with Terraform (Azure VM / Amazon EC2, with a shared Docker Compose stack)

## Case studies

[case-studies-iot-platforms](case-studies-iot-platforms/readme.md) shows complete IoT platforms with a simulated smart-lock company, Any Lock: ThingsBoard and SUPLA running locally in Docker, and an AWS event pipeline built with an AI coding agent.

## Remote development over SSH using Visual Studio Code

In case of issues with setting up your own PC (or a school's PC) try development on a Virtual Machine using the following tutorial: https://code.visualstudio.com/docs/remote/ssh-tutorial

## Resources
- [Azure For Students](https://azure.microsoft.com/en-us/free/students)
- [Azure Documentation](https://docs.microsoft.com/en-us/azure/)
- [IoT Hub Documentation](https://docs.microsoft.com/en-us/azure/iot-hub/)
- [AWS Free Tier](https://aws.amazon.com/free)
- [AWS Documentation](https://docs.aws.amazon.com/)
- [AWS IoT Core Documentation](https://docs.aws.amazon.com/iot/)

## License
The course material is available under the [MIT License](LICENSE). Third-party files keep their own terms: the sample app in exercise 5 comes from Microsoft ([MIT License](5-paas-web-app/LICENSE.md)), and the product logos and CA certificates belong to their owners.

## Contact
For any queries, please contact the course instructor at [lukasz.sawicki@cdv.pl](mailto:lukasz.sawicki@cdv.pl).
