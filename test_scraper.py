from scraper import JobScraper

scraper = JobScraper()
jobs = scraper.scrape_all_jobs()

print(f"Total jobs found: {len(jobs)}")
for job in jobs:
    print(f"\nTitle: {job['title']}")
    print(f"Company: {job['company']}")
    print(f"Location: {job['location']}")
    print(f"Source: {job['source']}")
    print(f"Link: {job['link']}")
    print("-" * 50)