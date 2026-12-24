pipeline {
  agent { label 'linux-lab' }
  triggers {
    pollSCM('H/5 * * * *')
  }
  options {
    skipDefaultCheckout()
    timestamps()
    timeout(time: 15, unit: 'MINUTES')
  }
  stages {
    stage('Checkout') {
      steps {
        checkout scm
      }
    }
    stage('Set up Python') {
      steps {
        sh 'python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt coverage'
      }
    }
    stage('Checks') {
      parallel {
        stage('Unit tests') {
          steps {
            sh '.venv/bin/coverage run -m unittest -v && .venv/bin/coverage xml'
          }
        }
        stage('Syntax check') {
          steps {
            sh '.venv/bin/python -m py_compile app.py test_app.py'
          }
        }
      }
    }
    stage('Package') {
      steps {
        sh 'tar -czf sre-lab-${BUILD_NUMBER}.tar.gz app.py requirements.txt Dockerfile'
        archiveArtifacts artifacts: 'sre-lab-*.tar.gz, coverage.xml', fingerprint: true
      }
    }
  }
  post {
    always {
      deleteDir()
    }
  }
}
