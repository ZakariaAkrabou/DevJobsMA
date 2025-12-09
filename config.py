import os
from dotenv import load_dotenv
from datetime import datetime, timedelta

load_dotenv()


DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
CHANNEL_ID = int(os.getenv('CHANNEL_ID', 0))

# Job Sources
JOB_SOURCES = {
    'linkedin': {
        'url': 'https://www.linkedin.com/jobs/search/?keywords=web%20development&location=Morocco&f_TPR=r259200',
        'enabled': True,
        'max_days': 3
    },
    'emploima': {
        'url': 'https://www.emploi.ma/recherche-jobs-maroc/',
        'enabled': True,
        'max_days': 3
    },
    'rekute': {
        'url': 'https://www.rekrute.com/offres.html',
        'enabled': True,
        'max_days': 3
    },
    'indeed': {
        'url': 'https://ma.indeed.com/emplois',
        'enabled': True,
        'max_days': 3
    }
}


WEB_DEV_KEYWORDS = [
    'web', 'web developer', 'developpeur web', 'frontend', 'front-end', 'front end',
    'backend', 'back-end', 'back end', 'fullstack', 'full-stack', 'full stack',
    'react', 'angular', 'vue', 'javascript', 'typescript', 'node', 'nodejs', 'node.js',
    'laravel', 'symfony', 'php', 'python', 'django', 'flask', 'java', 'spring',
    'mern', 'mean', 'nextjs', 'next.js', 'express', 'expressjs', 'mongodb', 'mysql',
    'postgresql', 'api', 'rest', 'graphql', 'mobile', 'react native', 'flutter'
]


MOROCCAN_CITIES = [
    'casablanca', 'rabat', 'marrakech', 'fes', 'tanger', 'agadir', 'meknes',
    'oujda', 'kenitra', 'tetouan', 'safi', 'sale', 'mohammedia', 'el jadida',
    'maroc', 'morocco'
]



UPDATE_INTERVAL_HOURS = 6
MAX_JOBS_PER_POST = 15
MAX_JOB_AGE_DAYS = 3 