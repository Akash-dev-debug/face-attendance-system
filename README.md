
# Checkpoint – Face Recognition Attendance System

Checkpoint is a face recognition-based attendance management system designed to automate student attendance recording. It combines Python, Flask and OpenCV with AWS cloud services to support attendance synchronisation, report storage and cloud-based analytics.

## Overview

Traditional attendance systems often require manual verification and record maintenance. Checkpoint uses facial recognition to identify registered students and record attendance through a web-based interface.

The application follows a hybrid architecture: facial recognition and the Flask application run locally, while AWS services provide cloud storage, data synchronisation and attendance analytics.

## Key Features

- Face-based student identification using OpenCV.
- Student registration and face dataset management.
- Automated attendance recording.
- Prevention of duplicate daily attendance.
- Admin authentication and protected management operations.
- Attendance records with date and student search.
- CSV attendance report generation.
- AWS S3 integration for report storage.
- AWS DynamoDB integration for student and attendance synchronisation.
- AWS Lambda integration for attendance summary generation.
- Dashboard statistics and attendance overview.

## Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python, Flask |
| Computer Vision | OpenCV, LBPH Face Recognizer |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |
| Cloud Storage | Amazon S3 |
| Cloud Database | Amazon DynamoDB |
| Serverless Computing | AWS Lambda |
| AWS SDK | Boto3 |
| Deployment / Testing | Waitress, Cloudflare Tunnel |

## System Architecture

### Local Application Layer

- Flask handles application routes and APIs.
- OpenCV performs face detection and recognition.
- SQLite stores student information and attendance records.
- The web interface provides registration, attendance and administrative functionality.

### AWS Cloud Layer

**Amazon S3**
- Stores exported attendance reports.
- Uses server-side encryption for uploaded reports.

**Amazon DynamoDB**
- Stores synchronised student records.
- Stores attendance records for cloud access.

**AWS Lambda**
- Retrieves student and attendance records from DynamoDB.
- Generates total student and attendance statistics.
- Produces department-wise attendance summaries.

### Data Flow

1. An administrator registers a student.
2. Facial samples are captured and used to train the recognition model.
3. The system identifies a registered student during attendance.
4. Attendance is recorded in the local SQLite database.
5. Student and attendance information is synchronised with DynamoDB when AWS is configured.
6. Attendance CSV reports can be uploaded to Amazon S3.
7. AWS Lambda processes DynamoDB records to generate cloud attendance summaries.

## Project Structure

```text
face-attendance-system/
│
├── app.py
├── database.py
├── face_utils.py
│
├── aws_s3.py
├── aws_dynamodb.py
├── aws_lambda.py
├── lambda_handler.py
│
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── templates/
│
├── static/
│   ├── css/
│   ├── js/
│   └── dataset/
│
└── trainer/
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Akash-dev-debug/face-attendance-system.git
cd face-attendance-system
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```cmd
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a reference.

```env
SECRET_KEY=your-secure-random-secret
ADMIN_PASSWORD=your-strong-admin-password
SESSION_COOKIE_SECURE=false
```

Use strong, private values. Never commit `.env` to GitHub.

### 5. Configure AWS

To enable cloud features:

- Configure AWS credentials using an IAM user or role with appropriately restricted permissions.
- Configure the AWS region.
- Create the required S3 bucket.
- Create the DynamoDB table with `record_id` as its partition key.
- Deploy `lambda_handler.py` as an AWS Lambda function.
- Configure the Lambda execution role to access the DynamoDB table.

The AWS resource names and credentials must match the configuration used by the AWS integration modules.

### 6. Run the application

```bash
python app.py
```

Open the application at:

```text
http://127.0.0.1:5000
```

For a production-style local server, Waitress can also be used:

```bash
waitress-serve --host=127.0.0.1 --port=5000 app:app
```

## Security Considerations

- Application secrets are stored in environment variables.
- Admin-protected routes require an authenticated session.
- Face dataset access is restricted.
- Sensitive local files and generated datasets are excluded through `.gitignore`.
- AWS access should use restricted IAM permissions.
- S3 uploads use server-side encryption.
- Never publish AWS credentials, private face datasets or database files.

## Current Architecture and Limitations

Checkpoint is a hybrid local and cloud-integrated prototype.

The Flask application, OpenCV recognition process and primary SQLite database operate locally. AWS services provide additional cloud capabilities for report storage, data synchronisation and analytics.

Cloud features require the corresponding AWS resources and credentials to be configured. The application does not claim to be fully hosted on AWS.

## Future Enhancements

- Complete AWS-hosted application deployment.
- Centralised cloud database architecture.
- Improved authentication and role-based access.
- Cloud-based monitoring and logging.
- Enhanced reporting and analytics.
- Scalable application hosting.

## Author

**Akash Upadhyay**

GitHub: https://github.com/Akash-dev-debug

## License

This project is intended for educational and demonstration purposes.
