pipeline {
  agent { label 'linux-lab' }
  parameters {
    string(name: 'OWNER', defaultValue: '', description: 'Your lab name, e.g. user5. Empty = the name of your Jenkins folder')
    string(name: 'SONAR_URL', defaultValue: '', description: 'SonarQube server. Empty = the class SonarQube (LAB_SONAR_URL)')
    string(name: 'ART_URL', defaultValue: '', description: 'Artifactory. Empty = the class Artifactory (LAB_ART_URL)')
    string(name: 'ART_REPO', defaultValue: 'training-local', description: 'Artifactory generic repository')
  }
  options {
    timestamps()
    timeout(time: 30, unit: 'MINUTES')
    disableConcurrentBuilds()
  }
  environment {
    SONAR_SCANNER_OPTS = '-Xmx512m'
  }
  stages {
    stage('Check inputs') {
      steps {
        script {
          env.OWNER_ID = params.OWNER?.trim() ?: env.JOB_NAME.split('/')[0]
          env.SONAR = params.SONAR_URL?.trim() ?: (env.LAB_SONAR_URL ?: 'http://localhost:9000')
          env.ART = params.ART_URL?.trim() ?: (env.LAB_ART_URL ?: '')
          env.ARTIFACT = "sre-lab-${env.OWNER_ID}-${env.BUILD_NUMBER}.tar.gz"
        }
        sh '[ -n "$ART" ] || { echo "No Artifactory address: fill ART_URL"; exit 1; }'
        sh 'echo "Owner $OWNER_ID, SonarQube $SONAR, Artifactory $ART, file $ARTIFACT"'
        sh '''
          case "$NODE_NAME" in agent-shared*) ;; agent-*)
            [ "$NODE_NAME" = "agent-$OWNER_ID" ] || { echo "This build ran on $NODE_NAME, not on your own agent agent-$OWNER_ID. Change agent { label 'linux-lab' } to agent { label '$OWNER_ID' } and build again."; exit 1; } ;;
          esac
        '''
      }
    }
    stage('Test') {
      steps {
        sh 'python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt coverage'
        sh '.venv/bin/coverage run -m unittest -v && .venv/bin/coverage xml'
      }
    }
    stage('Quality gate') {
      steps {
        withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
          sh '''
            sonar-scanner -Dsonar.host.url="$SONAR" \
              -Dsonar.projectKey="sre-lab-$OWNER_ID" -Dsonar.projectName="sre-lab-$OWNER_ID" \
              -Dsonar.qualitygate.wait=true -Dsonar.qualitygate.timeout=300
          '''
        }
      }
    }
    stage('Security') {
      steps {
        sh 'export TRIVY_CACHE_DIR="$HOME/.cache/trivy-$NODE_NAME"; trivy fs --scanners vuln,secret,misconfig --severity HIGH,CRITICAL --exit-code 1 .'
      }
    }
    stage('Package') {
      steps {
        sh 'tar -czf "$ARTIFACT" app.py requirements.txt Dockerfile && sha256sum "$ARTIFACT" | tee "$ARTIFACT.sha256"'
        archiveArtifacts artifacts: 'sre-lab-*.tar.gz*', fingerprint: true
      }
    }
    stage('Publish to Artifactory') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'artifactory-login', usernameVariable: 'ART_USER', passwordVariable: 'ART_PASS')]) {
          sh 'curl -fsS -u "$ART_USER:$ART_PASS" -T "$ARTIFACT" "$ART/$ART_REPO/$OWNER_ID/dev/$ARTIFACT"'
          sh 'curl -fsS -u "$ART_USER:$ART_PASS" -T "$ARTIFACT.sha256" "$ART/$ART_REPO/$OWNER_ID/dev/$ARTIFACT.sha256"'
        }
      }
    }
    stage('Promote') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'artifactory-login', usernameVariable: 'ART_USER', passwordVariable: 'ART_PASS')]) {
          sh '''
            curl -fsS -u "$ART_USER:$ART_PASS" -o promoted.tar.gz "$ART/$ART_REPO/$OWNER_ID/dev/$ARTIFACT"
            curl -fsS -u "$ART_USER:$ART_PASS" -T promoted.tar.gz "$ART/$ART_REPO/$OWNER_ID/release/$ARTIFACT"
            [ "$(sha256sum < promoted.tar.gz | cut -d' ' -f1)" = "$(cut -d' ' -f1 "$ARTIFACT.sha256")" ] && echo "Promoted: same checksum"
          '''
        }
      }
    }
  }
  post {
    always { deleteDir() }
  }
}
