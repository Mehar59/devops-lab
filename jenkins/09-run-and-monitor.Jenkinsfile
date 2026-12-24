pipeline {
  agent { label 'linux-lab' }
  parameters {
    booleanParam(name: 'FAIL_MODE', defaultValue: false, description: 'Tick to make the app answer 503, so the error-rate alert fires')
    string(name: 'LOAD_SECONDS', defaultValue: '180', description: 'How long to send traffic, in seconds')
  }
  options {
    timestamps()
    timeout(time: 20, unit: 'MINUTES')
    disableConcurrentBuilds()
  }
  stages {
    stage('Check agent') {
      steps {
        sh '''
          ME="${JOB_NAME%%/*}"
          case "$NODE_NAME" in agent-shared*) ;; agent-*)
            [ "$ME" = "$JOB_NAME" ] || [ "$NODE_NAME" = "agent-$ME" ] || { echo "This build ran on $NODE_NAME, not on your agent agent-$ME. Change agent { label 'linux-lab' } to agent { label '$ME' } and build again."; exit 1; } ;;
          esac
          echo "Running on $NODE_NAME as $ME"
        '''
        script {
          env.ME = env.JOB_NAME.split('/')[0]
          // On the shared agent every trainee has their own port (LAB_APP_PORTS: user1=8101,user2=8102,...)
          env.APP_PORT = sh(returnStdout: true, script: '''
            port=8080
            case "$NODE_NAME" in agent-shared*) port=$(echo "$LAB_APP_PORTS" | tr ',' '\\n' | sed -n "s/^$ME=//p") ;; esac
            echo "$port"
          ''').trim()
          if (!env.APP_PORT) { error("No app port for '${env.ME}': create this job inside your own folder (userN)") }
          env.APP = env.NODE_NAME.startsWith('agent-shared') ? "sre-lab-${env.ME}" : 'sre-lab'
        }
      }
    }
    stage('Build image') {
      steps {
        sh 'docker build -t "$APP:$BUILD_NUMBER" -t "$APP:latest" .'
      }
    }
    stage('Run app on your port') {
      steps {
        sh '''
          docker rm -f "$APP" >/dev/null 2>&1 || true
          FM=0; [ "$FAIL_MODE" = true ] && FM=1
          docker run -d --name "$APP" --restart unless-stopped --memory 128m -p "$APP_PORT:8080" \
            -e FAIL_MODE=$FM -e APP_VERSION=build-$BUILD_NUMBER "$APP:latest"
          for i in $(seq 1 30); do curl -fs "localhost:$APP_PORT/healthz" && break; sleep 1; done
          echo; echo "$APP runs on port $APP_PORT"; echo "FAIL_MODE=$FM. The metrics Prometheus reads:"
          curl -s localhost:$APP_PORT/metrics | grep '^lab_http' | head -5
        '''
      }
    }
    stage('Send traffic') {
      steps {
        sh '''
          end=$(( $(date +%s) + LOAD_SECONDS )); n=0
          while [ "$(date +%s)" -lt "$end" ]; do curl -s -o /dev/null localhost:$APP_PORT/; n=$((n+1)); sleep 0.2; done
          echo "Sent $n requests"
          curl -s localhost:$APP_PORT/metrics | grep '^lab_http_requests_total'
        '''
      }
    }
  }
  post {
    always {
      echo "Grafana: ${env.LAB_GRAFANA_URL ?: 'ask your trainer'} > Dashboards > Lab > Sample app SLO, owner = your name. Alerts: ${env.LAB_PROMETHEUS_URL ?: 'Prometheus'}/alerts"
    }
  }
}
