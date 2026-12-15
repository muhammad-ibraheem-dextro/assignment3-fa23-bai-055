pipeline {
    agent {
        label 'fa23-bai-055-linux'
    }

    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        timestamps()
    }

    triggers {
        pollSCM('* * * * *')
    }

    environment {
        REPORT_RECEIVER_URL = 'http://host.docker.internal:5001/report'
    }

    stages {
        stage('Checkout') {
            steps {
                script {
                    def scmVars = checkout scm
                    env.GIT_COMMIT = scmVars.GIT_COMMIT ?: ''
                }
            }
        }

        stage('Environment Check') {
            steps {
                sh '''
                    echo "=========================================="
                    echo "Job Name     : ${JOB_NAME}"
                    echo "Build Number : ${BUILD_NUMBER}"
                    echo "Agent Name   : ${NODE_NAME}"
                    echo "Workspace    : ${WORKSPACE}"
                    echo "Git Commit   : ${GIT_COMMIT}"
                    echo "Python       : $(python3 --version)"
                    echo "=========================================="
                '''
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv --clear .venv
                    .venv/bin/pip install -r requirements.txt
                '''
            }
        }

        stage('Test') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        rm -rf reports
                        mkdir -p reports
                        set +e
                        .venv/bin/python -m pytest -v --junitxml=reports/junit.xml tests/ > reports/pytest_output.txt 2>&1
                        TEST_EXIT=$?
                        set -e
                        cat reports/pytest_output.txt
                        exit $TEST_EXIT
                    '''
                }
            }
        }

        stage('Generate Report') {
            steps {
                sh '''
                    .venv/bin/python generate_report.py reports/junit.xml reports/test_report.json
                '''
            }
        }

        stage('Archive Artifacts') {
            steps {
                archiveArtifacts artifacts: 'reports/test_report.json, reports/junit.xml, reports/pytest_output.txt',
                                 fingerprint: true,
                                 allowEmptyArchive: false
            }
        }

        stage('Send Report') {
            steps {
                sh '''
                    echo "Sending test report to ${REPORT_RECEIVER_URL} ..."
                    curl -sf -X POST \
                        -H "Content-Type: application/json" \
                        -d @reports/test_report.json \
                        "${REPORT_RECEIVER_URL}"
                    echo ""
                    echo "Report delivered to local report receiver."
                '''
            }
        }
    }
}
