pipeline {
  agent { label 'linux-lab' }
  environment {
    DEMO_TOKEN = credentials('demo-token')
  }
  stages {
    stage('Secret text') {
      steps {
        sh 'echo "The token has ${#DEMO_TOKEN} characters"'
        sh 'echo "Printing it anyway: $DEMO_TOKEN"'
      }
    }
    stage('Username and password') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'demo-login', usernameVariable: 'DEMO_USER', passwordVariable: 'DEMO_PASS')]) {
          sh 'echo "User is $DEMO_USER"'
          sh 'test -n "$DEMO_PASS" && echo "Password received (masked)"'
        }
      }
    }
  }
}
