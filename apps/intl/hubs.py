"""Extra copy for the agency hub pages (guides index, industries index) of a language: a short guide to the
section and its questions. Kept outside the locale files, which must keep the same shape in all 15
languages; only the public languages need it (English today). Blocks: ("h2" | "p", text) or ("ul", [items])."""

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
                ("p", "You'll find the difference between the ad budget and the agency fee, the numbers a monthly report should show you, and the promises that are a warning sign. We update the guides when prices and platform rules change."),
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
                ("Which industries do you work with?", "We have dedicated pages for private tutors, maths and physics tutors, e-commerce brands, clinics and professional services. We work with other businesses too, as long as there is demand."),
                ("Can you advertise in regulated fields like healthcare?", "Yes, within the rules. Healthcare advertising has strict limits on what can be promised, so we build trust with informative content instead of claims."),
                ("When will I see results?", "Ad campaigns produce data in the first weeks; content and social media build up over a few months. At the end of every month you get a report showing what worked."),
            ),
        },
    },
}
