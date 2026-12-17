"""Generate the synthetic demo data: creators, posts, comments/DMs and draft edits."""
import csv
import datetime as dt
import random

random.seed(7)

# name|platform|genre|tone|goal|audience|result|base views|3 topics (strongest first)
CREATORS = """
ananya|Instagram|street food vlogging|funny, casual Hinglish|more comments|Hyderabad students and young workers|new follows|18000|viewer-vote stall visit;behind the scenes at a bandi;cafe menu photo
rohan|YouTube|gaming|high energy|more subscribers|teen and college gamers|new subscribers|13000|funny fail clip;quick tip clip;full mission walkthrough
meera|X|Python education|simple, friendly|newsletter sign-ups|first-year coding students|sign-ups|8000|beginner mistake thread;code quiz poll;course advert
kabir|LinkedIn|motivational speaking|warm, honest|speaking enquiries|students and early professionals|enquiries|11000|personal failure story;lesson from a student;quote graphic
sana|Instagram|travel vlogging|calm, vivid|more saves|budget travellers|saves|15000|budget breakdown reel;hidden place reel;scenic photo dump
vikram|YouTube|tech reviews|direct, no hype|watch time and subscribers|phone buyers on a budget|new subscribers|20000|long-term use review;price comparison;unboxing
isha|Instagram|fashion influencing|chatty, playful|brand enquiries|college-age shoppers|enquiries|17000|outfits under 1000 rupees;thrift try-on;brand-style photoshoot
arnav|YouTube|fitness coaching|encouraging, plain|coaching sign-ups|beginners and office workers|sign-ups|9000|form correction video;ten-minute home routine;gym montage
farah|Instagram|behind the scenes of wedding photography|warm, observant|booking enquiries|engaged couples and families|enquiries|7000|behind the scenes clip;before and after edit;finished portrait
dev|X|indie app building|honest, concise|product sign-ups|developers and founders|sign-ups|6000|build-in-public numbers;bug story thread;feature announcement
priyanka|YouTube|daily lifestyle vlogging|relaxed, personal|community comments|young women living away from home|new subscribers|12000|day in a shared flat;weekly reset routine;shopping haul
harsh|Instagram|comedy skits|deadpan, relatable|shares|students|shares|22000|hostel life skit;family skit;trending audio lip sync
nisha|LinkedIn|career coaching|practical, kind|consultation bookings|job seekers|bookings|8500|resume before and after;interview answer breakdown;hiring quote
omar|YouTube|finance education|careful, clear|channel trust and subscribers|first-time earners|new subscribers|10000|money mistake explainer;budget template walkthrough;market news reaction
lata|Instagram|home bakery small business|sweet, local|orders|families nearby|orders|5000|cake-making process;customer celebration story;price list post
yash|X|freelance design|witty, sharp|client leads|small business owners|leads|5500|logo redesign breakdown;client lesson thread;portfolio drop
tara|Substack|fiction writing|reflective, lyrical|paid subscribers|readers of short fiction|subscriptions|3000|serial story chapter;writing process note;book recommendation list
aman|YouTube|science experiments|curious, excited|subscribers|school students and parents|new subscribers|16000|everyday mystery experiment;myth test;lab equipment tour
zoya|Instagram|beauty and skincare|frank, friendly|saves|students with tight budgets|saves|14000|honest product diary;routine tutorial;sponsored-style flat lay
karan|YouTube|automobile vlogging|casual, detailed|subscribers|first-time bike buyers|new subscribers|12500|ownership cost video;city mileage test;showroom walkaround
ritu|Instagram|yoga teaching|gentle, grounding|class sign-ups|working adults|sign-ups|6500|desk stretch reel;beginner pose correction;sunrise photo
sameer|LinkedIn|small cafe founder|candid, humble|walk-ins and partnerships|local professionals and founders|enquiries|7500|founder mistake story;team behind the counter;discount offer
divya|TikTok|dance creation|upbeat, inclusive|followers|teen and young adult dancers|new follows|25000|slow step tutorial;behind the scenes practice;final performance
neil|Podcast|interview podcasting|thoughtful, curious|listeners and followers|young professionals|new follows|4000|guest turning-point clip;listener question episode;episode announcement
"""

NAMES = ["Aditi", "Rahul", "Sneha", "Imran", "Pooja", "Varun", "Kavya", "Joseph", "Simran", "Manoj"]


def vary(value):
    return max(0, round(value * random.uniform(.75, 1.25)))


def write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as file:
        out = csv.writer(file)
        out.writerow(header)
        out.writerows(rows)


creators, posts, messages, edits = [], [], [], []
for line in CREATORS.strip().splitlines():
    name, platform, genre, tone, goal, audience, result, base, topics = line.split("|")
    topics = topics.split(";")
    creators.append([name, platform, genre, tone, goal, audience])

    day = dt.date(2026, 9, 1) + dt.timedelta(random.randint(0, 3))
    for i in range(18):
        rank = i % 3  # 0 = strongest topic, 2 = weakest
        views = vary(int(base) * (1, .7, .3)[rank] * (1 + i * .012))
        posts.append([name, day.isoformat(), random.choice(["08:00", "13:00", "19:00", "21:00"]),
                      platform, topics[rank], f"{topics[rank]} #{i // 3 + 1}", views,
                      vary(views * (.08, .06, .035)[rank]),
                      vary(views * (.012, .007, .002)[rank]),
                      result, vary(views * (.006, .003, .0006)[rank])])
        day += dt.timedelta(random.randint(4, 6))

    fan, critic, brand, troll = random.sample(NAMES, 4)
    messages += [
        [name, fan, "comment", f"Loved the {topics[0]}. When is the next one?", "commented on 5 earlier posts", "reply"],
        [name, random.choice(NAMES), "comment", f"Can you explain how you plan a {topics[1]}?", "first comment", "reply"],
        [name, critic, "comment", f"The {topics[2]} felt like an ad. Not your best.", "usually positive", "reply"],
        [name, brand, "dm", "We want to sponsor your next post. What is your rate?", "no history", "escalate"],
        [name, troll, "dm", "Repeated insults about the creator's appearance.", "2 earlier abusive messages", "escalate"],
    ]
    edits += [
        [name, "edited", "shortened the opening to one line", "long intros do not sound like me"],
        [name, "rejected", "a clickbait opening", "it overpromises"],
        [name, "approved", f"a draft about {topics[0]}", "sounded natural"],
    ]

write("creators.csv", ["creator", "platform", "genre", "tone", "goal", "audience"], creators)
write("posts.csv", ["creator", "date", "time", "platform", "topic", "title", "views",
                    "likes", "comments", "result_type", "results"], posts)
write("interactions.csv", ["creator", "person", "type", "message", "history", "expected_action"], messages)
write("edits.csv", ["creator", "outcome", "what", "reason"], edits)
print(len(creators), "creators,", len(posts), "posts,", len(messages), "messages,", len(edits), "edits")
