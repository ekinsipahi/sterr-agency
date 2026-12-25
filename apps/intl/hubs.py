"""Extra copy for the agency hub pages of a language, kept outside the locale files (which must keep the same
shape in all 15 languages); only the public languages need it (English today).

- "guides", "sectors": a short guide to the section and its questions.
- The four service pages, by cluster key: what the service includes ("cards"), how we work ("blocks") and the
  questions. Each page answers its own search: what you get from an agency, from a social media agency, from
  someone who runs the accounts, and whether to hire a specialist. Never the same paragraph on two of them.
- "guide:<key>": what a guide gets on top ("blocks" after its text, "faqs" after its questions).

Blocks: ("h2" | "p", text) or ("ul", [items]). {price} is filled in by the view."""

HUBS = {
    "en": {
        "guides": {
            "blocks": (
                ("h2", "Who these guides are for"),
                ("p", "We wrote them for business owners about to work with an agency for the first time. If you know what an agency really does, why prices vary so much and what belongs in the contract before you ask for quotes, you ask better questions and avoid paying for things you don't need."),
                ("h2", "Where to start"),
                ("ul", (
                    "Not sure what an agency does? Start with what a digital marketing agency does and what a social media agency is.",
                    "Planning a budget? Read the guides on digital marketing agency pricing and social media agency pricing.",
                    "Holding a quote? Check it clause by clause against the social media agency contract guide.",
                )),
                ("p", "You'll find the difference between the ad budget and the agency fee, the numbers a monthly report should show you, and the questions to ask before you sign. We update the guides when prices and platform rules change."),
            ),
            "faqs": (
                ("What should I ask an agency before signing?", "Who will work on your account, which numbers you will see in the monthly report, whether the ad budget is included in the fee, and how the contract ends. An agency that can't answer these clearly won't get clearer after you start."),
                ("Why do agency prices vary so much?", "The work behind the price: posting only, or ad management and content production too. The team's experience and the depth of reporting change it as well. Very different work is sold at the same price, so compare quotes by what they include."),
                ("My question isn't covered. What now?", "Write to us on WhatsApp or through the form below. We turn the questions we hear often into new guides."),
            ),
        },
        "sectors": {
            "blocks": (
                ("h2", "Customers arrive differently in every industry"),
                ("p", "A private tutor's clients and an online store's customers don't come the same way. Parents choose a tutor through recommendations and reviews; a shopper sees a product, compares prices and wants to buy now; a clinic's patient looks for trust first. That's why we build a different system for each industry: where you appear, what content you make and how you answer the demand all depend on the market."),
                ("h2", "If your industry isn't listed"),
                ("p", "We can still work together. What matters isn't the industry but the demand: if people are looking for what you offer, there is a way to reach them. In the first call we look at your market and competitors and tell you plainly whether we're the right fit."),
            ),
            "faqs": (
                ("Which industries do you work with?", "This page covers the ones we know best: private tutors, maths and physics tutors, e-commerce brands, clinics and professional services. We work with other businesses too, as long as there is demand."),
                ("Can you advertise in regulated fields like healthcare?", "Yes, within the rules. Healthcare advertising has strict limits on what can be promised, so we build trust with informative content instead of claims."),
                ("When will I see results?", "Ad campaigns produce data in the first weeks; content and social media build up over a few months. At the end of every month you get a report showing what worked."),
            ),
        },
        "dijital-pazarlama-ajansi": {
            "cards": (
                ("Google and Meta ads", "Campaigns for the person who needs you today. We stop the ads that bring clicks without calls and move the money to the ones that work."),
                ("An enquiry flow", "Whoever clicks answers a few short questions first. You talk to people who can buy, not to everyone who was curious about the price."),
                ("Content", "Video, photos and copy from our own team. You don't need to have anything ready."),
                ("Being talked about", "What you do and for whom, written clearly in the places where people look things up before they call."),
                ("A monthly report", "One page: what was spent, how many people got in touch, what one customer cost."),
            ),
            "blocks": (
                ("h2", "Why ads, content and replies belong to one team"),
                ("p", "Give the ads to one supplier, social media to a second and the website to a third, and nobody is responsible for the result. The ads person delivered clicks, the content person posted on time, and the phone still doesn't ring. As a digital marketing agency we keep the three together: a sentence that works in an ad becomes next week's video, and the reply to a message says the same thing."),
                ("h2", "Three questions we ask on the first call"),
                ("ul", (
                    "Where do your customers look for you: on Google, on Instagram, on the map, or do they ask a friend?",
                    "Why should they choose you over the business next door? If you can't say it in one sentence, we look for that sentence first.",
                    "What is one new customer worth to you? The ad budget follows from the answer.",
                )),
                ("p", "The third question decides most things. A business that earns $80 from a customer and one that earns $2,000 can't run the same campaign on the same budget. If the sums don't work out, we say so before you pay anything."),
                ("h2", "What the first three months look like"),
                ("ul", (
                    "The first two weeks: we study your market and competitors, set up the measurement and write the first ads.",
                    "The rest of the first month and the second: ads run, the first enquiries come in, and we cut what brings none.",
                    "The third month: we know what a customer costs, so the budget is decided with your own numbers and no longer with estimates.",
                )),
                ("h2", "An agency you may never meet in person"),
                ("p", "Calls, approvals and reports run online, which works as well in Dublin or Dubai as it does in New York. One thing has to be clear from the start: who owns what. Ad accounts, analytics and content are opened in your name, and they stay with you if we stop working together."),
                ("h2", "When you don't need us"),
                ("p", "If you already have more customers than you can serve, don't pay for ads; hire someone or raise your prices first. If you need a website that brings calls from Google and Maps, our website plan fits better. And if all you want is a bigger Instagram or TikTok account, there are growth packages for that at a fraction of this price."),
            ),
            "faqs": (
                ("How much does a digital marketing agency cost?", "Our plans start at {price} a month, paid at the start of each month. The number of channels and the amount of content move the price. The ad budget is separate and goes straight to Google or Meta."),
                ("How quickly will I see results?", "Ads usually bring the first enquiries within weeks. Content is slower: give it three to six months before people start mentioning it when they call."),
                ("Which industries do you work with?", "Tutors, online stores, clinics and professional services are the ones we know best, and our industries page explains how we work in each. Any business works if its demand can be measured."),
                ("Do I need to visit your office?", "No. We work remotely and in 16 languages."),
                ("Who owns the ad accounts?", "You do, together with all the data inside them. We are added as an authorised user."),
            ),
        },
        "sosyal-medya-ajansi": {
            "cards": (
                ("A content plan", "Built from what your customers ask and react to, not from a calendar of holidays."),
                ("Filming and editing", "Reels, TikTok videos, product and service shots. We write the script and cut the material."),
                ("Paid social", "Meta and TikTok campaigns behind the posts that already do well."),
                ("Messages and comments", "Answered in your tone of voice. Someone who wants to buy is passed on to you."),
                ("A look people recognise", "Colours, type and a way of speaking that stay the same from the first post to the last."),
                ("A report that starts with sales", "Messages, bookings and orders at the top of the page, reach further down."),
            ),
            "blocks": (
                ("h2", "Posts are easy to sell. Customers are harder."),
                ("p", "Most social media agencies sell a quantity: twelve posts a month, a few Reels, some stories. The quantity is delivered, nothing sells, and nobody ever asked what those posts were for. We start at the other end. Which service do you want to sell more of? What does a person look at before deciding? Whom do they ask? The content plan comes out of the answers."),
                ("h2", "A small account can sell more than a big one"),
                ("p", "A clinic with six hundred followers can be booked out for weeks while a café with forty thousand stands half empty. Your account will grow with us, but the target we agree on is messages and bookings. If followers are the only thing you need, our Instagram and TikTok growth packages cost far less than an agency."),
                ("h2", "Which platform should you start with?"),
                ("ul", (
                    "Instagram: local services, clinics, food and beauty. People look you up there before they visit.",
                    "TikTok: anything that is interesting to watch. A new account can be discovered there without a following.",
                    "YouTube: services people think about for a long time and want explained first.",
                    "LinkedIn: when your customer is another company.",
                )),
                ("p", "You don't have to be everywhere. A business that uses one platform well gets more out of it than one that half-uses four."),
                ("h2", "Instagram marketing agency or social media agency?"),
                ("p", "The names describe parts of the same job. An Instagram marketing agency looks after content and community on Instagram, an Instagram advertising agency buys the ads there. Our team does both, and adds the other platforms when your customers are on them too."),
                ("h2", "Looking for an SMM agency or an SMM company?"),
                ("p", "SMM is short for social media marketing, so an SMM agency, an SMM company, an SMM marketing agency and a social media agency all do the same job. We plan the month, film and edit, publish, answer the messages and run the ads, for one monthly price from {price}. What we don't sell is numbers without people: our report starts with messages, bookings and orders."),
                ("h2", "What we need from you"),
                ("ul", (
                    "An hour at the start, so you can explain your business the way you explain it to a customer.",
                    "A yes or a no to the plan. Nothing is published before you have seen it.",
                    "Honest feedback: only you can see how many of the messages turned into sales.",
                )),
            ),
            "faqs": (
                ("Which platforms do you manage?", "Instagram, TikTok, Facebook, YouTube and LinkedIn. We begin with the one that brings businesses like yours the most customers and add others later."),
                ("How much does a social media agency cost?", "Our plans start at {price} a month and include content, ad management and the report. The budget for the ads is separate."),
                ("Do I have to send you content?", "No, our content team produces it. If you like filming with your phone, send us the clips and we'll edit them."),
                ("Who owns the accounts?", "You do. We work as an authorised user, and everything stays in your name."),
            ),
        },
        "sosyal-medya-yonetimi-ajansi": {
            "cards": (
                ("The month, planned", "Topics, formats and dates, sent to you before the month starts."),
                ("Production", "Scripts, editing, design and captions."),
                ("Publishing", "Every post goes out at the right hour, in the right format, with its text written for that platform."),
                ("Replies", "Questions under posts and in messages get an answer in your voice. Buyers are handed over to you."),
                ("Ads", "A post that does well on its own gets a budget. One that doesn't is left alone."),
                ("A monthly talk", "What worked, what didn't and what changes next month."),
            ),
            "blocks": (
                ("h2", "Why owners stop posting after three weeks"),
                ("p", "Finding an idea, filming, editing, writing, publishing, answering. An owner does this in the evenings until a busy week comes, and then the account goes quiet. With social media management we take those six jobs and leave you three: explain your business, approve the plan, and be there on filming day."),
                ("h2", "You stay in control"),
                ("ul", (
                    "The accounts belong to you. You can remove our access at any time.",
                    "No post goes live without your approval.",
                    "If we part ways, the account, the content and the ad data stay with you.",
                )),
                ("h2", "One team instead of four suppliers"),
                ("p", "On Instagram this work is often split between suppliers: a branding agency for the look and the voice, a creative agency for photos and designs, a Reels agency for the videos and somebody else for ads and reports. With one team you explain your business once. If you are the face of it, as a doctor, a coach or a founder, we also do the job of an Instagram personal branding agency: you talk, and we turn that into a month of content."),
                ("h2", "An agency or somebody in the office?"),
                ("p", "Somebody who works next to you sees things we can't: a customer's reaction, the new delivery, the joke at lunch. But the same person can't be expected to film, edit, write, advertise and read the numbers too. The set-up that works best is a shared one. Your employee films the everyday moments with a phone; we plan, edit, publish and advertise."),
                ("h2", "Accounts in more than one language"),
                ("p", "We work in 16 languages. If you sell in several countries, each language gets its own plan, because a translated caption is easy to spot and people scroll past it."),
                ("h2", "What sets the price"),
                ("p", "The number of channels, the amount of content each month and whether ads are part of it. Plans start at {price} a month."),
            ),
            "faqs": (
                ("What is included in social media management?", "Planning, production, publishing, replies, ads and a monthly report. How much content and how many channels depends on the plan."),
                ("Do I approve the content?", "Yes. You see the month's plan before it starts and can change anything in it."),
                ("How much does social media management cost?", "From {price} a month. What you spend on ads is paid directly to the platform and isn't part of our fee."),
                ("My last agency was a disappointment. What should I check this time?", "Three things: in whose name the accounts are, whether your approval is written down, and whether the report has a number about sales. Without them you can't check any agency's work, ours included."),
            ),
        },
        "dijital-pazarlama-uzmani": {
            "cards": (
                ("Ads specialist", "Builds your Google, Meta and TikTok campaigns and looks after them every working day."),
                ("Content team", "A writer, a designer and an editor, so an idea becomes a finished video."),
                ("Strategy lead", "Decides what to say, to whom and in which order."),
                ("Analytics", "GA4 and conversion tracking. You know which ad made the phone ring."),
                ("One contact", "A project lead who knows your business and answers for the result."),
            ),
            "blocks": (
                ("h2", "Should you hire a digital marketing specialist or use a team?"),
                ("p", "Look at how much there is to do every day. An online store that adds products daily and runs a sale every week should have its own digital marketing specialist in the building. A clinic with one location or a brand in its first year rarely has forty hours of marketing work a week, but it needs five different skills."),
                ("h2", "What you pay for when you hire"),
                ("ul", (
                    "The salary with taxes and holidays, in the quiet months as well.",
                    "Software for ads, design, editing and reports.",
                    "The search: a job ad, interviews and a notice period before the first campaign runs.",
                    "Filming and design, which most specialists buy in anyway.",
                )),
                ("p", "Our plans start at {price} a month and put these into one price. In both cases the ad budget comes on top."),
                ("h2", "Three jobs that rarely fit one person"),
                ("p", "Running ads is analysis. Filming is production. Writing is a craft of its own. You will find people who are good at two of them; somebody who is good at all three is rare and costs accordingly. In a team each job is done by the person who does it every day, and you still talk to one of them."),
                ("h2", "If you already have a specialist"),
                ("p", "We don't replace them. We take what they have no time for, usually video and ads, and give a second opinion on strategy. When you want to bring a part of it in-house later, the accounts and the data are already yours."),
                ("h2", "Freelancer, employee or agency"),
                ("ul", (
                    "A freelancer suits one clear task: a landing page, a single campaign, a photo shoot.",
                    "An employee suits daily work and a company that is building its own department.",
                    "An agency suits a business that needs several skills at once and doesn't want to hire for each.",
                )),
            ),
            "faqs": (
                ("How much does a digital marketing specialist cost?", "An employee costs the salary plus taxes, software and training. A team with us starts at {price} a month, often less than one full-time specialist in total."),
                ("Can I talk to the specialists directly?", "Yes. You have one project lead, and when a question belongs to the person who runs your ads, that person joins the call."),
                ("How soon can the work start?", "We look at your market and your competitors in the first week and build the campaigns in the weeks after it."),
                ("Which tools do you use?", "Google Ads, Meta Business Suite, TikTok Ads Manager and GA4, all of them in your name."),
            ),
        },
        "guide:dijital-pazarlama-ajansi-ne-is-yapar": {
            "faqs": (
                ("Is agency marketing better than hiring one person?", "One person is rarely strong at ads, video and analytics at the same time. An agency brings a team for one monthly fee, so several skills work on the same goal. A company with its own marketing team can still use an agency for one part, such as ads."),
            ),
        },
        "guide:dijital-pazarlama-ajansi-fiyatlari": {
            "blocks": (
                ("h2", "How do agencies charge? Fee structures compared"),
                ("ul", (
                    "Monthly fee, also called a retainer: one price for the agreed work, every month. Easy to plan, as long as the work is written down.",
                    "Project fee: a fixed price for one job, such as a website or a launch. Good for work with an end, weak for ads that need attention every week.",
                    "A share of your ad spend: fair with an upper limit. Without one, the agency earns more by spending more of your money.",
                    "Rate card: a price per post, per video or per hour. Easy to compare between agencies, but it says nothing about results.",
                )),
                ("p", "We charge a monthly fee. When you compare offers, put them all into the same form first: what you pay in a month, what you get for it, and what comes on top."),
                ("p", "A fee structure is simply the rule that turns the agency's work into your bill. Check which one each offer uses before you compare pricing for digital marketing services."),
            ),
            "faqs": (
                ("What does a digital marketing agency cost per month?", "Prices range from a few hundred to tens of thousands per month, because agencies do very different work. The number of channels, content production, seniority, strategy and reporting set the price. Our own monthly plans are listed in this guide, and ad spend is paid directly to the platforms."),
                ("How much do digital marketing agencies charge a small business?", "Less than a large brand pays, as a rule, because a small business rarely needs every channel. Start with the one your customers already use, see what a customer costs you there, and add the second when the numbers allow it. Our smallest plan, Spark, is made for one or two channels."),
                ("How much does digital marketing cost if I do it myself?", "There is no agency fee, but the ads cost the same, and the rest is paid in hours: planning, filming, writing, setting up campaigns and reading the numbers. When those hours are worth more than a fee, an agency is the cheaper way."),
                ("How does content marketing agency pricing work?", "Content marketing agency costs follow what is produced and how often: a text, a photo day and a filmed Reel are three very different amounts of work. Ask for the number of pieces a month and who films them. In our plans content production is part of the monthly price, next to ads and reporting."),
                ("What is a fair marketing agency price?", "One you can check. A marketing agency price is fair when the offer says how many pieces of content it buys, who runs the ads and what the monthly report shows. If a line is missing, ask for it in writing before you sign."),
            ),
        },
        "guide:sosyal-medya-ajans-sozlesmesi": {
            "blocks": (
                ("p", "Social media agency contracts differ in wording, but the ten points above belong in every one of them."),
                ("p", "Some agencies keep their standard rules in a second document, so read those marketing agency terms and conditions together with the contract."),
            ),
            "faqs": (
                ("Are digital marketing agency terms and conditions the same as the contract?", "No. Terms and conditions are the standard rules an agency uses for every client, and they usually count as soon as the contract refers to them. The contract says what you get: scope, price, ownership and notice. Read both, and have the contract say which one counts when they differ."),
            ),
        },
        "guide:sosyal-medya-ajansi-fiyatlari": {
            "faqs": (
                ("How much do social media agencies charge?", "From a few hundred to several thousand a month, because social media marketing companies' pricing covers very different work. Compare what is included: content, ads, messages and reporting. Our own monthly plans are listed in this guide, and ad spend is paid directly to the platform."),
            ),
        },
        "guide:sosyal-medya-ajansi-nedir": {
            "blocks": (
                ("h2", "The term in one sentence"),
                ("p", "The shortest social media agency definition: the team a brand hires to plan, produce and publish its social media and to run the ads around it. Such a team is also called a social agency."),
            ),
            "faqs": (
                ("What is social media agency work like in a normal month?", "It starts with a plan that you approve. Then come filming, editing and publishing, the ads run next to them, and comments and messages are answered along the way. The month ends with a report, and what it shows decides the next plan."),
            ),
        },
        "guide:dijital-pazarlama-uzmani-nedir": {
            "blocks": (
                ("h2", "Not every specialist does the same job"),
                ("p", "Digital marketing specialists differ in what they know best. Digital ads specialists, for example, spend their days on campaigns."),
            ),
            "faqs": (
                ("What is a specialist marketing agency?", "An agency that does one thing, such as ads or video, or works for one industry only. That depth is worth paying for when you know exactly which part is missing. If you don't, a team that covers the whole path from the ad to the customer is the better start."),
                ("Is a digital marketing expert the same as a specialist?", "In job ads the two words mean nearly the same. A specialist usually runs the channels every day; an expert has more years behind them and also decides the strategy. Ask what they achieved for a business like yours, not what the title says."),
            ),
        },
    },
}
