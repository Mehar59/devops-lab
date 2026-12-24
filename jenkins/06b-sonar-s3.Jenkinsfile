// Level 6b: the Day 2 CI pipeline for small instances (t2.medium or t2.micro).
// Same stages as level 6, but artifacts go to S3 instead of Artifactory, and the
// quality gate is read by the scanner itself, so no SonarQube webhook is needed.
// SonarQube: your own server (SONAR_URL http://localhost:9000) or SonarQube Cloud
// (SONAR_URL https://sonarcloud.io plus SONAR_ORG). Credential: Secret text, ID sonar-token.
pipeline {
  agent { label 'linux-lab' }
  parameters {
    string(name: 'OWNER', defaultValue: '', description: 'Your unique id (artifact name and SonarQube project key)')
    string(name: 'SONAR_URL', defaultValue: '', description: 'SonarQube server; empty = the class SonarQube (LAB_SONAR_URL), or https://sonarcloud.io')
    string(name: 'SONAR_ORG', defaultValue: '', description: 'SonarQube Cloud organization key (leave empty for your own server)')
    string(name: 'ARTIFACT_BUCKET', defaultValue: '', description: 'S3 bucket for artifacts (your state bucket works)')
  }
  options {
    timestamps()
    timeout(time: 30, unit: 'MINUTES')
    disableConcurrentBuilds()
  }
  environment {
    ARTIFACT = "sre-lab-${params.OWNER}-${env.BUILD_NUMBER}.tar.gz"
    SONAR_SCANNER_OPTS = '-Xmx512m'
  }
  stages {
    stage('Check inputs') {
      steps {
        sh '[ -n "$OWNER" ] && [ -n "$ARTIFACT_BUCKET" ] || { echo "Fill OWNER and ARTIFACT_BUCKET"; exit 1; }'
        sh 'free -m'
      }
    }
    stage('Test') {
      steps {
        sh 'python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt coverage'
        sh '.venv/bin/coverage run -m unittest -v && .venv/bin/coverage xml'
      }
    }
    stage('Quality + gate') {
      steps {
        withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
          sh '''
            SONAR_URL="${SONAR_URL:-${LAB_SONAR_URL:-http://localhost:9000}}"
            KEY="sre-lab-${OWNER}"; ORG_ARG=""
            if [ -n "$SONAR_ORG" ]; then KEY="${SONAR_ORG}_sre-lab-${OWNER}"; ORG_ARG="-Dsonar.organization=$SONAR_ORG"; fi
            sonar-scanner -Dsonar.host.url="$SONAR_URL" $ORG_ARG \
              -Dsonar.projectKey="$KEY" -Dsonar.projectName="sre-lab-${OWNER}" \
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
    stage('Publish to S3') {
      steps {
        sh 'aws s3 cp "$ARTIFACT" "s3://$ARTIFACT_BUCKET/artifacts/dev/$ARTIFACT"'
        sh 'aws s3 cp "$ARTIFACT.sha256" "s3://$ARTIFACT_BUCKET/artifacts/dev/$ARTIFACT.sha256"'
      }
    }
    stage('Promote') {
      steps {
        sh '''
          aws s3 cp "s3://$ARTIFACT_BUCKET/artifacts/dev/$ARTIFACT" "s3://$ARTIFACT_BUCKET/artifacts/release/$ARTIFACT"
          aws s3 cp "s3://$ARTIFACT_BUCKET/artifacts/release/$ARTIFACT" promoted.tar.gz
          [ "$(sha256sum < promoted.tar.gz | cut -d' ' -f1)" = "$(cut -d' ' -f1 "$ARTIFACT.sha256")" ] && echo "Promoted: same checksum"
        '''
      }
    }
  }
  post {
    always { deleteDir() }
  }
}
