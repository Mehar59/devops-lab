pipeline {
  agent { label 'linux-lab' }

  parameters {
    string(name: 'OWNER', defaultValue: 'user13', description: 'Lab name')
    string(name: 'APP_PORT', defaultValue: '8113', description: '8100 plus lab number')
  }

  options {
    timeout(time: 30, unit: 'MINUTES')
    disableConcurrentBuilds()
  }

  environment {
    PKG = "sre-lab-${params.OWNER}-${env.BUILD_NUMBER}.tar.gz"
    KEY = "sre-lab-${params.OWNER}"
    REPO = "${env.LAB_ART_URL}/training-local/${params.OWNER}"
    SONAR_SCANNER_OPTS = '-Xmx512m'
  }

  stages {
    stage('Test') {
      steps {
        sh '''
          python3 -m venv .venv
          .venv/bin/pip install -q -r requirements.txt coverage
          .venv/bin/coverage run --include=app.py -m unittest -v
          .venv/bin/coverage report
          .venv/bin/coverage xml
        '''
      }
    }

    stage('Package') {
      steps {
        sh '''
          tar -czf "$PKG" app.py requirements.txt Dockerfile
          sha256sum "$PKG" | tee "$PKG.sha256"
        '''
        archiveArtifacts artifacts: 'sre-lab-*.tar.gz*, coverage.xml'
      }
    }

    stage('SonarQube') {
      steps {
        withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
          script {
            // the scanner waits for the gate and returns an error code if it fails
            def code = sh(returnStatus: true, script: '''
              sonar-scanner -Dsonar.host.url="$LAB_SONAR_URL" -Dsonar.projectKey="$KEY" -Dsonar.projectName="$KEY" -Dsonar.qualitygate.wait=true -Dsonar.qualitygate.timeout=600
            ''')
            if (!fileExists('.scannerwork/report-task.txt')) {
              error "SonarQube analysis did not run (exit code ${code})"
            }
            sh '''
              curl -fsS -u "$SONAR_TOKEN:" -o gate.json "$LAB_SONAR_URL/api/qualitygates/project_status?projectKey=$KEY"
              curl -fsS -u "$SONAR_TOKEN:" -o coverage.json "$LAB_SONAR_URL/api/measures/component?component=$KEY&metricKeys=coverage"
              jq -r .projectStatus.status gate.json > gate.txt
              jq -r .component.measures[0].value coverage.json > coverage.txt
            '''
            env.GATE = readFile('gate.txt').trim()
            echo "Quality gate: ${env.GATE}, coverage: ${readFile('coverage.txt').trim()}%"
            if (env.GATE != 'OK') {
              unstable("Quality gate failed, build ${env.BUILD_NUMBER} will not be promoted")
            }
          }
        }
      }
    }

    stage('Publish to dev') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'artifactory-login', usernameVariable: 'ART_USER', passwordVariable: 'ART_PASS')]) {
          sh '''
            curl -fsS -u "$ART_USER:$ART_PASS" -T "$PKG" "$REPO/dev/$PKG"
            curl -fsS -u "$ART_USER:$ART_PASS" -T "$PKG.sha256" "$REPO/dev/$PKG.sha256"
          '''
        }
      }
    }

    stage('Promote') {
      when { expression { env.GATE == 'OK' } }
      steps {
        withCredentials([usernamePassword(credentialsId: 'artifactory-login', usernameVariable: 'ART_USER', passwordVariable: 'ART_PASS')]) {
          sh '''
            curl -fsS -u "$ART_USER:$ART_PASS" -o dev.tar.gz "$REPO/dev/$PKG"
            curl -fsS -u "$ART_USER:$ART_PASS" -T dev.tar.gz "$REPO/release/$PKG"
            curl -fsS -u "$ART_USER:$ART_PASS" -o release.tar.gz "$REPO/release/$PKG"
            BUILD_SHA=$(cut -d" " -f1 "$PKG.sha256")
            RELEASE_SHA=$(sha256sum release.tar.gz | cut -d" " -f1)
            echo "build sha256:   $BUILD_SHA"
            echo "release sha256: $RELEASE_SHA"
            if [ "$BUILD_SHA" != "$RELEASE_SHA" ]; then
              echo "Checksums are different"
              exit 1
            fi
            echo "Checksums match, $PKG is in release"
          '''
        }
      }
    }

    stage('Deploy') {
      when { expression { env.GATE == 'OK' } }
      steps {
        withCredentials([usernamePassword(credentialsId: 'artifactory-login', usernameVariable: 'ART_USER', passwordVariable: 'ART_PASS')]) {
          sh '''
            rm -rf deploy && mkdir deploy
            curl -fsS -u "$ART_USER:$ART_PASS" "$REPO/release/$PKG" | tar -xz -C deploy
          '''
        }
        sh '''
          docker build -q -t "$KEY:$BUILD_NUMBER" deploy
          # shop-OWNER is my practice container, it uses the same port
          docker rm -f "$KEY" "shop-$OWNER" 2>/dev/null || true
          docker run -d --name "$KEY" --memory 128m -p "$APP_PORT:8080" -e GIT_COMMIT -e BUILD_NUMBER "$KEY:$BUILD_NUMBER"
          set +x
          for i in $(seq 1 20); do
            curl -fsS "localhost:$APP_PORT/healthz" 2>/dev/null && break
            sleep 1
          done
          echo
          curl -fsS "localhost:$APP_PORT/healthz" >/dev/null
          curl -fsS "localhost:$APP_PORT/version"
          echo
          for i in $(seq 1 180); do
            curl -s -o /dev/null "localhost:$APP_PORT/"
            sleep 0.5
          done
          curl -s "localhost:$APP_PORT/metrics" | grep "^lab_http_requests_total"
        '''
      }
    }
  }

  post {
    always { deleteDir() }
  }
}
