pipeline {
  agent { label 'linux-lab' }
  parameters {
    string(name: 'DOCKERHUB_USER', defaultValue: '', description: 'Your Docker Hub user name')
  }
  environment {
    DOCKER_CONFIG = "${WORKSPACE_TMP}/docker"   // your own Docker login: the agent is shared
  }
  stages {
    stage('Build image') {
      steps {
        script {
          def sha = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
          env.IMAGE = "${params.DOCKERHUB_USER}/sre-lab:${sha}"
        }
        sh 'docker build -t "$IMAGE" .'
      }
    }
    stage('Scan image') {
      steps {
        sh 'export TRIVY_CACHE_DIR="$HOME/.cache/trivy-$NODE_NAME"; trivy image --severity HIGH,CRITICAL --exit-code 1 "$IMAGE"'
      }
    }
    stage('Push image') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub', usernameVariable: 'REG_USER', passwordVariable: 'REG_TOKEN')]) {
          sh 'mkdir -p "$DOCKER_CONFIG" && echo "$REG_TOKEN" | docker login -u "$REG_USER" --password-stdin'
          sh 'docker push "$IMAGE"'
          sh 'docker image inspect "$IMAGE" --format "{{json .RepoDigests}}"'
        }
      }
    }
  }
  post {
    always {
      sh 'docker logout || true'
    }
  }
}
