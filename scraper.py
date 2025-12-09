import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime, timedelta
from typing import List, Dict
import time
import config

class JobScraper:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
    def is_web_dev_job(self, title: str, description: str) -> bool:
        """Check if job is web development related"""
        if not title or not description:
            return False
            
        text = f"{title} {description}".lower()
        
       
        has_tech_keyword = any(keyword.lower() in text for keyword in config.WEB_DEV_KEYWORDS)
        
       
        is_in_morocco = any(city.lower() in text for city in config.MOROCCAN_CITIES)
        
        return has_tech_keyword and is_in_morocco
    
    def is_recent_job(self, date_text: str) -> bool:
        """Check if job was posted within last 3 days"""
        if not date_text:
            return False
            
        today = datetime.now()
        date_text = date_text.lower()
        
       
        if any(word in date_text for word in ['aujourd\'hui', 'today', 'just now', 'à l\'instant', 'maintenant']):
            return True
            
     
        if 'hier' in date_text or 'yesterday' in date_text:
            return True
            
       
        days_pattern = r'(\d+)\s*(?:jour|jours|day|days|d)'
        match = re.search(days_pattern, date_text)
        if match:
            days_ago = int(match.group(1))
            return days_ago <= config.MAX_JOB_AGE_DAYS
            
        
        date_patterns = [
            r'(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})',
            r'(\d{1,2})\s+(?:jan|fév|mar|avr|mai|jun|jul|aoû|sep|oct|nov|déc)',
            r'(\d{1,2})\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)'
        ]
        
        for pattern in date_patterns:
            if re.search(pattern, date_text):
              
                return True
                
        return False
    
    def extract_salary(self, text: str) -> str:
        """Extract salary information if available"""
        patterns = [
            r'(\d{2,5}\s*(?:dh|dhs|mad|dhs/mois|dh/mois|mad/mois))',
            r'(à partir de \d{2,5}\s*(?:dh|dhs|mad))',
            r'(\d{2,5}\s*[-à]\s*\d{2,5}\s*(?:dh|dhs|mad))',
            r'(\d{2,5}\s*-\s*\d{2,5}\s*(?:dh|dhs|mad))'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        return "Non specifie"
    
    def clean_text(self, text: str) -> str:
        """Clean and truncate text"""
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text).strip()
        if len(text) > 300:
            text = text[:300] + '...'
        return text
    
    def scrape_linkedin(self) -> List[Dict]:
        """Scrape LinkedIn jobs for Morocco"""
        jobs = []
        try:
            params = {
                'keywords': 'web development',
                'location': 'Morocco',
                'f_TPR': 'r259200',  
                'f_WT': '2', 
                'start': 0
            }
            
            response = self.session.get(
                'https://www.linkedin.com/jobs/search/',
                params=params,
                timeout=10
            )
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
              
                job_cards = soup.find_all('div', {'class': 'base-search-card'})
                
                for card in job_cards[:10]:
                    try:
                     
                        title_elem = card.find('h3', {'class': 'base-search-card__title'})
                        title = title_elem.text.strip() if title_elem else ''
                        
                       
                        company_elem = card.find('h4', {'class': 'base-search-card__subtitle'})
                        company = company_elem.text.strip() if company_elem else 'Entreprise non specifiee'
                        
                      
                        location_elem = card.find('span', {'class': 'job-search-card__location'})
                        location = location_elem.text.strip() if location_elem else 'Maroc'
                        
                       
                        date_elem = card.find('time', {'class': 'job-search-card__listdate'})
                        date_text = date_elem.text.strip() if date_elem else ''
                        
                       
                        link_elem = card.find('a', {'class': 'base-card__full-link'})
                        link = link_elem['href'] if link_elem else ''
                        
                       
                        if not self.is_recent_job(date_text):
                            continue
                        
                      
                        description = self.get_linkedin_description(link) if link else ''
                        
                     
                        if self.is_web_dev_job(title, description):
                            salary = self.extract_salary(description)
                            
                            jobs.append({
                                'title': title,
                                'company': company,
                                'location': location,
                                'link': link,
                                'source': 'LinkedIn',
                                'description': self.clean_text(description),
                                'salary': salary,
                                'date_posted': date_text if date_text else datetime.now().strftime('%d/%m/%Y'),
                                'date_found': datetime.now().strftime('%Y-%m-%d')
                            })
                        
                        time.sleep(0.5)  
                        
                    except Exception as e:
                        continue
                        
        except Exception as e:
            print(f"LinkedIn scraping error: {e}")
        
        return jobs
    
    def get_linkedin_description(self, url: str) -> str:
        """Get job description from LinkedIn detail page"""
        try:
            if not url:
                return ""
                
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
               
                selectors = [
                    'div.description__text',
                    'div.show-more-less-html__markup',
                    'div.description',
                    'div.job-details'
                ]
                
                for selector in selectors:
                    desc_div = soup.select_one(selector)
                    if desc_div:
                        return desc_div.get_text(' ', strip=True)
                        
        except Exception as e:
            pass
            
        return "Description non disponible"
    
    def scrape_emploima(self) -> List[Dict]:
        """Scrape Emploi.ma jobs"""
        jobs = []
        try:
            params = {
                'keywords': 'developpeur',
                'cible': 'offres',
                'filtre_par_defaut': 'oui'
            }
            
            response = self.session.get(
                config.JOB_SOURCES['emploima']['url'],
                params=params,
                timeout=10
            )
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
               
                job_items = soup.find_all('div', {'class': ['job-item', 'offre-item']})
                
                for item in job_items[:15]:
                    try:
                        
                        title_elem = item.find('h2') or item.find('h3') or item.find('a', {'class': 'titre'})
                        title = title_elem.text.strip() if title_elem else ''
                        
                       
                        company_elem = item.find('div', {'class': 'company'}) or item.find('span', {'class': 'societe'})
                        company = company_elem.text.strip() if company_elem else 'Entreprise non specifiee'
                        
                       
                        location_elem = item.find('div', {'class': 'location'}) or item.find('span', {'class': 'ville'})
                        location = location_elem.text.strip() if location_elem else 'Maroc'
                        
                       
                        date_elem = item.find('div', {'class': 'date'}) or item.find('span', {'class': 'date-publication'})
                        date_text = date_elem.text.strip() if date_elem else ''
                        
                     
                        link_elem = item.find('a', href=True)
                        if link_elem:
                            link = link_elem['href']
                            if link.startswith('/'):
                                link = 'https://www.emploi.ma' + link
                        else:
                            link = ''
                        
                       
                        if not self.is_recent_job(date_text):
                            continue
                        
                        
                        description = self.get_emploima_description(link) if link else ''
                        
                       
                        if self.is_web_dev_job(title, description):
                            salary = self.extract_salary(description)
                            
                            jobs.append({
                                'title': title,
                                'company': company,
                                'location': location,
                                'link': link,
                                'source': 'Emploi.ma',
                                'description': self.clean_text(description),
                                'salary': salary,
                                'date_posted': date_text if date_text else datetime.now().strftime('%d/%m/%Y'),
                                'date_found': datetime.now().strftime('%Y-%m-%d')
                            })
                        
                        time.sleep(0.5)
                        
                    except Exception as e:
                        continue
                        
        except Exception as e:
            print(f"Emploi.ma scraping error: {e}")
        
        return jobs
    
    def get_emploima_description(self, url: str) -> str:
        """Get job description from Emploi.ma detail page"""
        try:
            if not url:
                return ""
                
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                
                selectors = [
                    'div.job-description',
                    'div.description-offre',
                    'div.detail-offre',
                    'div.post-content',
                    'article'
                ]
                
                for selector in selectors:
                    desc_div = soup.select_one(selector)
                    if desc_div:
                        return desc_div.get_text(' ', strip=True)
                        
        except Exception as e:
            pass
            
        return "Description non disponible"
    
    def scrape_rekrute(self) -> List[Dict]:
        """Scrape ReKrute.com jobs"""
        jobs = []
        try:
            
            for page in range(1, 4):
                params = {
                    's': 'developpeur',
                    'p': page,
                    'd': '3' 
                }
                
                response = self.session.get(
                    config.JOB_SOURCES['rekute']['url'],
                    params=params,
                    timeout=10
                )
                
                if response.status_code != 200:
                    break
                    
                soup = BeautifulSoup(response.text, 'html.parser')
                
             
                job_items = soup.find_all('div', {'class': ['offer-item', 'job-item']})
                
                for item in job_items[:10]:
                    try:
                        
                        title_elem = item.find('h2') or item.find('h3') or item.find('a', {'class': 'title'})
                        title = title_elem.text.strip() if title_elem else ''
                        
                        
                        company_elem = item.find('div', {'class': 'company'}) or item.find('span', {'class': 'company-name'})
                        company = company_elem.text.strip() if company_elem else 'Entreprise non specifiee'
                        
                        
                        location_elem = item.find('div', {'class': 'location'}) or item.find('span', {'class': 'location'})
                        location = location_elem.text.strip() if location_elem else 'Maroc'
                        
                      
                        date_elem = item.find('div', {'class': 'date'}) or item.find('span', {'class': 'date'})
                        date_text = date_elem.text.strip() if date_elem else ''
                        
                       
                        link_elem = item.find('a', href=True)
                        if link_elem:
                            link = link_elem['href']
                            if link.startswith('/'):
                                link = 'https://www.rekrute.com' + link
                        else:
                            link = ''
                        
                        
                        if not self.is_recent_job(date_text):
                            continue
                        
                       
                        description = self.get_rekrute_description(link) if link else ''
                        
                      
                        if self.is_web_dev_job(title, description):
                            salary = self.extract_salary(description)
                            
                            jobs.append({
                                'title': title,
                                'company': company,
                                'location': location,
                                'link': link,
                                'source': 'ReKrute',
                                'description': self.clean_text(description),
                                'salary': salary,
                                'date_posted': date_text if date_text else datetime.now().strftime('%d/%m/%Y'),
                                'date_found': datetime.now().strftime('%Y-%m-%d')
                            })
                        
                        time.sleep(0.5)
                        
                    except Exception as e:
                        continue
                
             
                if not job_items:
                    break
                    
        except Exception as e:
            print(f"ReKrute scraping error: {e}")
        
        return jobs
    
    def get_rekrute_description(self, url: str) -> str:
        """Get job description from ReKrute detail page"""
        try:
            if not url:
                return ""
                
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
               
                selectors = [
                    'div.description',
                    'div.job-description',
                    'div.offer-description',
                    'div.content',
                    'article'
                ]
                
                for selector in selectors:
                    desc_div = soup.select_one(selector)
                    if desc_div:
                        return desc_div.get_text(' ', strip=True)
                        
        except Exception as e:
            pass
            
        return "Description non disponible"
    
    def scrape_indeed(self) -> List[Dict]:
        """Scrape Indeed.ma jobs"""
        jobs = []
        try:
            params = {
                'q': 'developpeur web',
                'l': 'Maroc',
                'fromage': '3',  
                'sort': 'date'
            }
            
            response = self.session.get(
                config.JOB_SOURCES['indeed']['url'],
                params=params,
                timeout=10
            )
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                
                job_cards = soup.find_all('div', {'class': ['job_seen_beacon', 'cardOutline']})
                
                for card in job_cards[:10]:
                    try:
                       
                        title_elem = card.find('h2', {'class': 'jobTitle'})
                        title = title_elem.text.strip() if title_elem else ''
                        
                       
                        company_elem = card.find('span', {'class': 'companyName'})
                        company = company_elem.text.strip() if company_elem else 'Entreprise non specifiee'
                        
                        
                        location_elem = card.find('div', {'class': 'companyLocation'})
                        location = location_elem.text.strip() if location_elem else 'Maroc'
                        
                       
                        date_elem = card.find('span', {'class': 'date'})
                        date_text = date_elem.text.strip() if date_elem else ''
                        
                       
                        link_elem = title_elem.find('a') if title_elem else None
                        if link_elem:
                            link = 'https://ma.indeed.com' + link_elem['href']
                        else:
                            link = ''
                        
                       
                        if not self.is_recent_job(date_text):
                            continue
                        
                       
                        description = self.get_indeed_description(link) if link else ''
                        
                       
                        if self.is_web_dev_job(title, description):
                            salary = self.extract_salary(description)
                            
                            jobs.append({
                                'title': title,
                                'company': company,
                                'location': location,
                                'link': link,
                                'source': 'Indeed',
                                'description': self.clean_text(description),
                                'salary': salary,
                                'date_posted': date_text if date_text else datetime.now().strftime('%d/%m/%Y'),
                                'date_found': datetime.now().strftime('%Y-%m-%d')
                            })
                        
                        time.sleep(0.5)
                        
                    except Exception as e:
                        continue
                        
        except Exception as e:
            print(f"Indeed scraping error: {e}")
        
        return jobs
    
    def get_indeed_description(self, url: str) -> str:
        """Get job description from Indeed detail page"""
        try:
            if not url:
                return ""
                
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                
                desc_div = soup.find('div', {'id': 'jobDescriptionText'})
                if desc_div:
                    return desc_div.get_text(' ', strip=True)
                    
               
                desc_div = soup.find('div', {'class': 'job-description'})
                if desc_div:
                    return desc_div.get_text(' ', strip=True)
                    
        except Exception as e:
            pass
            
        return "Description non disponible"
    
    def scrape_all_jobs(self) -> List[Dict]:
        """Scrape jobs from all enabled sources"""
        all_jobs = []
        
        print("Scraping LinkedIn...")
        if config.JOB_SOURCES['linkedin']['enabled']:
            linkedin_jobs = self.scrape_linkedin()
            all_jobs.extend(linkedin_jobs)
            print(f"Found {len(linkedin_jobs)} jobs on LinkedIn")
        
        print("Scraping Emploi.ma...")
        if config.JOB_SOURCES['emploima']['enabled']:
            emploima_jobs = self.scrape_emploima()
            all_jobs.extend(emploima_jobs)
            print(f"Found {len(emploima_jobs)} jobs on Emploi.ma")
        
        print("Scraping ReKrute...")
        if config.JOB_SOURCES['rekute']['enabled']:
            rekute_jobs = self.scrape_rekrute()
            all_jobs.extend(rekute_jobs)
            print(f"Found {len(rekute_jobs)} jobs on ReKrute")
        
        print("Scraping Indeed...")
        if config.JOB_SOURCES['indeed']['enabled']:
            indeed_jobs = self.scrape_indeed()
            all_jobs.extend(indeed_jobs)
            print(f"Found {len(indeed_jobs)} jobs on Indeed")
        
       
        unique_jobs = []
        seen = set()
        
        for job in all_jobs:
            if not job.get('title') or not job.get('company'):
                continue
                
            key = f"{job['title'].lower()}_{job['company'].lower()}"
            if key not in seen:
                seen.add(key)
                unique_jobs.append(job)
        
        
        unique_jobs.sort(key=lambda x: x.get('date_found', ''), reverse=True)
        
       
        recent_jobs = []
        three_days_ago = datetime.now() - timedelta(days=config.MAX_JOB_AGE_DAYS)
        
        for job in unique_jobs:
            try:
                job_date = datetime.strptime(job.get('date_found', ''), '%Y-%m-%d')
                if job_date >= three_days_ago:
                    recent_jobs.append(job)
            except:
                
                recent_jobs.append(job)
        
        print(f"Total unique recent jobs: {len(recent_jobs)}")
        return recent_jobs[:config.MAX_JOBS_PER_POST]