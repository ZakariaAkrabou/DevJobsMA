import discord
from discord.ext import commands, tasks
from discord.ui import Button, View
import asyncio
import config
from scraper import JobScraper
from datetime import datetime
import os

from dotenv import load_dotenv
load_dotenv()


intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)
scraper = JobScraper()

posted_jobs_cache = set()

class JobView(View):
    """View with buttons for job actions"""
    def __init__(self, job_link: str):
        super().__init__(timeout=180)
        
        
        apply_button = Button(
            label="Postuler",
            style=discord.ButtonStyle.url,
            url=job_link
        )
        self.add_item(apply_button)
        
        
        save_button = Button(
            label="Sauvegarder",
            style=discord.ButtonStyle.secondary,
            custom_id="save_job"
        )
        self.add_item(save_button)

@bot.event
async def on_ready():
    print(f'Bot connected as {bot.user.name}')
    print(f'Bot ID: {bot.user.id}')
    print(f'Connected to {len(bot.guilds)} server(s)')
    print('----------------------------------------')
    
    
    if not scrape_jobs.is_running():
        scrape_jobs.start()

@tasks.loop(hours=config.UPDATE_INTERVAL_HOURS)
async def scrape_jobs():
    """Main job scraping task"""
    try:
        channel = bot.get_channel(config.CHANNEL_ID)
        if not channel:
            print("Channel not found. Check CHANNEL_ID in config.py")
            return
        
        print("Searching for new job offers...")
        
        
        new_jobs = scraper.scrape_all_jobs()
        
        if not new_jobs:
            await channel.send("Aucune nouvelle offre d'emploi trouvee pour le moment.")
            return
        
        
        fresh_jobs = []
        for job in new_jobs:
            job_key = f"{job['title']}_{job['company']}_{job['source']}"
            if job_key not in posted_jobs_cache:
                posted_jobs_cache.add(job_key)
                fresh_jobs.append(job)
        
        if not fresh_jobs:
            await channel.send("Toutes les offres recentes ont deja ete partagees.")
            return
        
        print(f"Found {len(fresh_jobs)} new job offers")
        
        
        today = datetime.now().strftime("%d/%m/%Y")
        summary_embed = discord.Embed(
            title=f"OFFRE D'EMPLOI DU JOUR - {today}",
            description=f"**{len(fresh_jobs)} nouvelles offres** de developpement web au Maroc\n*Source: LinkedIn, Emploi.ma, ReKrute, Indeed*",
            color=discord.Color.green()
        )
        summary_embed.set_footer(text="DevJobsMA - Mises a jour toutes les 6 heures")
        await channel.send(embed=summary_embed)
        
        
        for i, job in enumerate(fresh_jobs, 1):
           
            embed = discord.Embed(
                title=job['title'],
                color=discord.Color.blue()
            )
            
            embed.add_field(name="Entreprise", value=job['company'], inline=True)
            embed.add_field(name="Localisation", value=job['location'], inline=True)
            embed.add_field(name="Source", value=job['source'], inline=True)
            
            if 'salary' in job and job['salary'] != "Non specifie":
                embed.add_field(name="Salaire", value=job['salary'], inline=True)
            
            if 'date_posted' in job:
                embed.add_field(name="Date de publication", value=job['date_posted'], inline=True)
            
            embed.add_field(name="Description", value=job['description'], inline=False)
            
            embed.add_field(name="Postuler", value=f"[Cliquez ici]({job['link']})", inline=False)
            
            embed.set_footer(text=f"Offre {i}/{len(fresh_jobs)} - {job.get('date_found', '')}")
            
          
            view = JobView(job['link'])
            
          
            await channel.send(embed=embed, view=view)
            
            
            await asyncio.sleep(2)
        
        print("All job offers have been sent successfully")
        
    except Exception as e:
        print(f"Error during scraping: {e}")
        import traceback
        traceback.print_exc()

@bot.command(name='jobs')
async def manual_scrape(ctx):
    """Commande manuelle pour rechercher des emplois"""
    await ctx.send("Recherche manuelle des offres d'emploi en cours...")
    
    try:
        new_jobs = scraper.scrape_all_jobs()
        
        if not new_jobs:
            await ctx.send("Aucune offre d'emploi trouvee.")
            return
        
        
        for job in new_jobs[:3]:
            embed = discord.Embed(
                title=job['title'],
                color=discord.Color.gold()
            )
            embed.add_field(name="Entreprise", value=job['company'])
            embed.add_field(name="Localisation", value=job['location'])
            embed.add_field(name="Source", value=job['source'])
            embed.add_field(name="Date", value=job.get('date_posted', 'Recente'))
            embed.add_field(name="Lien", value=f"[Postuler]({job['link']})", inline=False)
            await ctx.send(embed=embed)
        
        if len(new_jobs) > 3:
            await ctx.send(f"{len(new_jobs) - 3} autres offres disponibles.")
    
    except Exception as e:
        await ctx.send(f"Erreur: {e}")

@bot.command(name='stats')
async def show_stats(ctx):
    """Afficher les statistiques du bot"""
    embed = discord.Embed(
        title="STATISTIQUES DevJobsMA",
        color=discord.Color.purple()
    )
    
    embed.add_field(name="Bot", value="DevJobsMA v1.0", inline=False)
    embed.add_field(name="Derniere mise a jour", value=datetime.now().strftime("%d/%m/%Y %H:%M"), inline=False)
    embed.add_field(name="Intervalle de mise a jour", value=f"Toutes les {config.UPDATE_INTERVAL_HOURS} heures", inline=False)
    embed.add_field(name="Localisation", value="Maroc", inline=False)
    embed.add_field(name="Domaine", value="Developpement Web", inline=False)
    embed.add_field(name="Sources", value="LinkedIn, Emploi.ma, ReKrute, Indeed", inline=False)
    embed.add_field(name="Filtre date", value="3 derniers jours seulement", inline=False)
    
    embed.set_footer(text="Cree pour la communaute tech marocaine")
    
    await ctx.send(embed=embed)

@bot.command(name='helpme')
async def show_help(ctx):
    """Afficher l'aide"""
    embed = discord.Embed(
        title="AIDE - DevJobsMA",
        description="Bot de veille d'offres d'emploi web au Maroc",
        color=discord.Color.orange()
    )
    
    embed.add_field(
        name="Commandes disponibles",
        value="""
        !jobs - Rechercher manuellement des offres
        !stats - Afficher les statistiques du bot
        !helpme - Afficher ce message d'aide
        """,
        inline=False
    )
    
    embed.add_field(
        name="Fonctionnalites",
        value="""
        - Mises a jour automatiques toutes les 6 heures
        - Filtre specifique developpement web
        - Localisation: Maroc uniquement
        - Derniers 3 jours seulement
        - Sources multiples
        - Boutons de postulation directs
        """,
        inline=False
    )
    
    embed.add_field(
        name="Mots-cles recherches",
        value="React, Angular, Vue, Node.js, Laravel, PHP, JavaScript, Full Stack, etc.",
        inline=False
    )
    
    await ctx.send(embed=embed)

@bot.event
async def on_interaction(interaction: discord.Interaction):
    """Handle button interactions"""
    if interaction.type == discord.InteractionType.component:
        if interaction.data['custom_id'] == 'save_job':
            await interaction.response.send_message(
                "Offre sauvegardee",
                ephemeral=True
            )


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        await ctx.send("Commande non reconnue. Utilisez !helpme pour voir les commandes disponibles.")
    else:
        await ctx.send(f"Erreur: {error}")


if __name__ == "__main__":
   
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        print("ERROR: DISCORD_TOKEN not defined in .env file")
        print("Please create a .env file with: DISCORD_TOKEN=your_token")
        exit(1)
    
    print("Starting DevJobsMA...")
    bot.run(token)