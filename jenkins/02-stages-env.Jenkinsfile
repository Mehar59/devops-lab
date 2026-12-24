pipeline {
  agent { label 'linux-lab' }
  environment {
    APP_NAME = 'sre-lab'
    GREETING = "Building ${env.JOB_NAME}"
  }
  stages {
    stage('Info') {
      steps {
        echo "${GREETING}, build number ${env.BUILD_NUMBER}"
        sh 'whoami && hostname && pwd'
      }
    }
    stage('Tools') {
      steps {
        sh '''
          python3 --version
          git --version
          terraform version
          docker --version
        '''
      }
    }
    stage('Write a file') {
      steps {
        sh 'echo "$APP_NAME built by build $BUILD_NUMBER" > build-info.txt'
        archiveArtifacts artifacts: 'build-info.txt'
      }
    }
  }
}
