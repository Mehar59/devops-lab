pipeline {
  agent { label 'linux-lab' }
  parameters {
    string(name: 'TARGET', defaultValue: 'dev', description: 'Environment name')
    choice(name: 'LEVEL', choices: ['quick', 'full'], description: 'How much to run')
    booleanParam(name: 'FAIL_ON_PURPOSE', defaultValue: false, description: 'Fail the build to see post { failure }')
  }
  options {
    timeout(time: 10, unit: 'MINUTES')
    buildDiscarder(logRotator(numToKeepStr: '10'))
  }
  stages {
    stage('Always runs') {
      steps {
        echo "Target is ${params.TARGET}, level is ${params.LEVEL}"
      }
    }
    stage('Only when full') {
      when { expression { params.LEVEL == 'full' } }
      steps {
        echo 'Running the full set of checks'
      }
    }
    stage('Maybe fail') {
      when { expression { params.FAIL_ON_PURPOSE } }
      steps {
        error('Failing on purpose to show the failure path')
      }
    }
  }
  post {
    success { echo 'Build passed' }
    failure { echo 'Build failed: open the red stage and read its log' }
    always { echo "Finished build ${env.BUILD_NUMBER}" }
  }
}
