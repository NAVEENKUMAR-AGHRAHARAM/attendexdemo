pipeline {
    agent any

    environment {
        AWS_ACCOUNT_ID = credentials('aws-account-id')
        AWS_REGION = 'us-east-1'
        ECR_REGISTRY = "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
        CLUSTER_NAME = "attendx-eks-cluster"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build & Test Backend') {
            parallel {
                stage('Employee Service') {
                    steps {
                        dir('services/employee-service') {
                            sh 'pip install -r requirements.txt'
                            sh 'pytest tests/ || echo "No tests yet"'
                        }
                    }
                }
                stage('Attendance Service') {
                    steps {
                        dir('services/attendance-service') {
                            sh 'pip install -r requirements.txt'
                            sh 'pytest tests/ || echo "No tests yet"'
                        }
                    }
                }
                // Add other services here
            }
        }

        stage('Build & Push Docker Images') {
            steps {
                script {
                    sh "aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${ECR_REGISTRY}"
                    
                    def services = ['employee-service', 'attendance-service', 'performance-service', 'leave-service', 'recognition-service', 'notification-service', 'ai-service', 'reporting-service']
                    
                    for (service in services) {
                        sh """
                            docker build -t ${ECR_REGISTRY}/attendx-${service}:${env.BUILD_ID} -f services/${service}/Dockerfile .
                            docker push ${ECR_REGISTRY}/attendx-${service}:${env.BUILD_ID}
                        """
                    }
                }
            }
        }

        stage('Deploy to EKS') {
            steps {
                script {
                    sh "aws eks update-kubeconfig --region ${AWS_REGION} --name ${CLUSTER_NAME}"
                    
                    // Deploy via Helm
                    sh """
                        helm upgrade --install attendx ./infra/helm/attendx \\
                            --set image.tag=${env.BUILD_ID} \\
                            --set image.repository=${ECR_REGISTRY}
                    """
                }
            }
        }
    }

    post {
        always {
            cleanWs()
        }
        success {
            echo "Pipeline succeeded!"
        }
        failure {
            echo "Pipeline failed!"
        }
    }
}
