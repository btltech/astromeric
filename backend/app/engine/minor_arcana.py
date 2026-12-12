"""
The 56 Minor Arcana, so a draw uses the full 78-card deck.

Meanings follow the common Rider-Waite-Smith reading of each card, written in
our own words. Cards are numbered after the Major Arcana (0-21): Wands 22-35,
Cups 36-49, Swords 50-63, Pentacles 64-77, each suit running Ace to King.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

SUITS = ("Wands", "Cups", "Swords", "Pentacles")
RANKS = (
    "Ace",
    "Two",
    "Three",
    "Four",
    "Five",
    "Six",
    "Seven",
    "Eight",
    "Nine",
    "Ten",
    "Page",
    "Knight",
    "Queen",
    "King",
)

# (keywords, upright, reversed, advice) for each card, Ace to King.
_CARDS: Dict[str, List[Tuple[List[str], str, str, str]]] = {
    "Wands": [
        (
            ["spark", "inspiration", "new venture"],
            "A fresh spark of energy. Something wants to begin.",
            "The spark is there but stalls. Find what is blocking the start.",
            "Take the first small step on the idea that excites you most.",
        ),
        (
            ["planning", "choice", "future"],
            "You can see further than before. Plan the next move.",
            "Fear of leaving the familiar keeps the plan on paper.",
            "Write down where you want to be in a year.",
        ),
        (
            ["expansion", "foresight", "progress"],
            "What you set in motion is spreading. Look ahead.",
            "Delays test your patience. Check what you can still steer.",
            "Follow up on something you started last month.",
        ),
        (
            ["celebration", "home", "stability"],
            "A moment to celebrate what you have built together.",
            "Tension at home or a celebration that feels hollow.",
            "Mark a recent win with the people who helped.",
        ),
        (
            ["competition", "friction", "debate"],
            "Ideas clash. Friction can sharpen everyone if kept fair.",
            "Avoiding conflict lets it simmer. Say it kindly.",
            "Pick the one disagreement worth having and let the rest go.",
        ),
        (
            ["recognition", "success", "confidence"],
            "Your effort is seen. Accept the credit.",
            "Waiting for praise that does not come. Value your own work.",
            "Share something you are proud of.",
        ),
        (
            ["standing firm", "defence", "conviction"],
            "Hold your ground. You have earned your position.",
            "Worn down by defending. Choose which battles matter.",
            "Say no to one demand that is not yours to meet.",
        ),
        (
            ["speed", "movement", "news"],
            "Things move fast. Messages and momentum arrive.",
            "Rushing causes mistakes, or news is held up.",
            "Answer the message you have been putting off.",
        ),
        (
            ["resilience", "persistence", "last stretch"],
            "Tired but nearly there. Keep going.",
            "Exhaustion turns into suspicion. Rest before you push.",
            "Protect an hour today for recovery.",
        ),
        (
            ["burden", "responsibility", "overload"],
            "Carrying too much. The load is yours to share.",
            "Putting a burden down at last, or refusing help.",
            "Hand one task to someone else.",
        ),
        (
            ["curiosity", "discovery", "enthusiasm"],
            "Curious news or an exciting idea. Explore it.",
            "Enthusiasm without follow-through.",
            "Learn the basics of something that excites you.",
        ),
        (
            ["action", "adventure", "boldness"],
            "Bold action and a hunger for adventure.",
            "Impatience and haste. Slow down before you leap.",
            "Act on a plan, but check the details first.",
        ),
        (
            ["warmth", "confidence", "determination"],
            "Warm, confident and magnetic. Lead with heart.",
            "Confidence slips into jealousy or self-doubt.",
            "Encourage someone who is just starting out.",
        ),
        (
            ["vision", "leadership", "entrepreneur"],
            "A leader with vision. Take charge of the direction.",
            "Leading without listening, or expecting too much.",
            "Describe your goal so clearly others can follow it.",
        ),
    ],
    "Cups": [
        (
            ["new feelings", "love", "compassion"],
            "A new feeling opens up: love, friendship or creativity.",
            "Feelings held back or poured out where they are not met.",
            "Do one kind thing with no expectation of return.",
        ),
        (
            ["partnership", "connection", "attraction"],
            "A meeting of equals. Mutual respect and attraction.",
            "Imbalance in a bond. Talk about what each of you needs.",
            "Tell someone what they mean to you.",
        ),
        (
            ["friendship", "community", "joy"],
            "Friends, laughter and shared good news.",
            "Too much of a good thing, or a friend left out.",
            "Make plans with people who lift you.",
        ),
        (
            ["apathy", "reflection", "missed offer"],
            "Bored or withdrawn, you may miss what is being offered.",
            "Waking up to an opportunity you overlooked.",
            "Notice one good thing you have been ignoring.",
        ),
        (
            ["loss", "regret", "grief"],
            "Mourning what was lost. Not everything is gone.",
            "Moving on and forgiving, slowly.",
            "Let yourself feel it, then look at what remains.",
        ),
        (
            ["memories", "innocence", "kindness"],
            "Sweet memories and simple kindness.",
            "Living in the past or idealising it.",
            "Reach out to someone from your past.",
        ),
        (
            ["choices", "daydreams", "illusion"],
            "Many options, some of them fantasy. Choose carefully.",
            "Clarity returns. You see what is real.",
            "List your options and cross out the ones that are wishes.",
        ),
        (
            ["walking away", "search", "deeper meaning"],
            "Leaving something that no longer fulfils you.",
            "Afraid to leave, or drifting without a purpose.",
            "Ask what you are really looking for.",
        ),
        (
            ["contentment", "wish fulfilled", "satisfaction"],
            "A wish comes true. Enjoy it.",
            "Satisfaction that depends on things, not people.",
            "Savour something you already have.",
        ),
        (
            ["harmony", "family", "happiness"],
            "Emotional fulfilment and harmony at home.",
            "Strain behind a happy picture. Be honest with each other.",
            "Spend unhurried time with the people closest to you.",
        ),
        (
            ["sensitivity", "intuition", "creative offer"],
            "A tender message or a creative idea arrives.",
            "Moodiness or a feeling you do not trust.",
            "Write down a dream or a hunch.",
        ),
        (
            ["romance", "charm", "invitation"],
            "An invitation or a romantic gesture.",
            "Moodiness, unrealistic hopes or promises not kept.",
            "Follow your heart, but keep your word.",
        ),
        (
            ["empathy", "care", "intuition"],
            "Calm, caring and intuitive. Hold space for others.",
            "Caring for everyone but yourself.",
            "Check in with your own feelings first.",
        ),
        (
            ["emotional balance", "calm", "diplomacy"],
            "Steady emotions and wise counsel.",
            "Holding feelings in until they spill over.",
            "Respond, do not react, to anything that stings today.",
        ),
    ],
    "Swords": [
        (
            ["clarity", "truth", "breakthrough"],
            "A clear idea cuts through confusion.",
            "Muddled thinking or a harsh truth used as a weapon.",
            "Say plainly what you think about one thing.",
        ),
        (
            ["stalemate", "indecision", "avoidance"],
            "Stuck between two choices, eyes closed.",
            "Information comes in and the choice becomes clear.",
            "Gather one more fact, then decide.",
        ),
        (
            ["heartbreak", "sorrow", "painful truth"],
            "A painful truth hurts but clears the air.",
            "Healing begins. Release the pain you keep replaying.",
            "Let one old hurt go.",
        ),
        (
            ["rest", "recovery", "contemplation"],
            "Rest and recover. Stillness is productive now.",
            "Restlessness or burnout from refusing to stop.",
            "Take a proper break with no screen.",
        ),
        (
            ["conflict", "winning at a cost", "tension"],
            "A win that costs more than it gains.",
            "Wanting to make peace after a quarrel.",
            "Ask whether being right is worth it.",
        ),
        (
            ["transition", "moving on", "calmer waters"],
            "Leaving trouble behind for calmer ground.",
            "Unfinished business follows you. Deal with it.",
            "Close one loose end.",
        ),
        (
            ["strategy", "secrecy", "cunning"],
            "Acting alone and quietly. Watch for shortcuts.",
            "A secret comes out, or a change of heart.",
            "Check that your plan is honest.",
        ),
        (
            ["restriction", "fear", "self-doubt"],
            "Feeling trapped, though the way out is closer than it seems.",
            "Seeing the bindings were loose all along.",
            "Name the fear, then test it.",
        ),
        (
            ["worry", "anxiety", "sleeplessness"],
            "Worry is loudest at night. Most of it will not happen.",
            "The worst passes. Reach out for help.",
            "Tell someone what keeps you up.",
        ),
        (
            ["ending", "rock bottom", "release"],
            "Something ends for good. The only way now is up.",
            "Recovery, slowly, after a hard ending.",
            "Accept that it is over and plan the next step.",
        ),
        (
            ["curiosity", "new ideas", "vigilance"],
            "Eager to learn and quick to question.",
            "Gossip or talking before thinking.",
            "Ask a good question instead of giving an opinion.",
        ),
        (
            ["ambition", "drive", "fast thinking"],
            "Charging ahead with a sharp mind.",
            "Recklessness and words that wound.",
            "Think it through before you send it.",
        ),
        (
            ["independence", "honesty", "clear boundaries"],
            "Clear, fair and direct. Speak your truth.",
            "Coldness or bitterness after a hurt.",
            "Set one boundary kindly and firmly.",
        ),
        (
            ["authority", "intellect", "fairness"],
            "Judge with logic and fairness.",
            "Power used without compassion.",
            "Make one decision on facts, not feelings.",
        ),
    ],
    "Pentacles": [
        (
            ["opportunity", "prosperity", "new start"],
            "A practical opportunity: work, money or health.",
            "A chance missed or poor planning.",
            "Put a little money or time into something that will grow.",
        ),
        (
            ["balance", "adaptability", "juggling"],
            "Juggling priorities. Stay flexible.",
            "Overcommitted. Something has to give.",
            "Drop one commitment that drains you.",
        ),
        (
            ["teamwork", "skill", "collaboration"],
            "Skilled work done together. Your craft is noticed.",
            "Poor teamwork or work that goes unseen.",
            "Ask for feedback on your work.",
        ),
        (
            ["security", "saving", "control"],
            "Holding on to what you have. Security matters.",
            "Clinging too tightly, or spending to feel better.",
            "Review one regular expense.",
        ),
        (
            ["hardship", "insecurity", "exclusion"],
            "A lean time. Help is nearer than it looks.",
            "Recovery after hardship; accept the help.",
            "Ask for help with one practical problem.",
        ),
        (
            ["generosity", "giving", "sharing"],
            "Giving and receiving in fair measure.",
            "Strings attached, or giving more than you can.",
            "Give or accept help without keeping score.",
        ),
        (
            ["patience", "long-term view", "investment"],
            "The harvest is slow. Keep tending it.",
            "Impatience with results, or effort without reward.",
            "Look at how far one project has come.",
        ),
        (
            ["craft", "diligence", "practice"],
            "Steady practice builds mastery.",
            "Perfectionism or doing the same thing without growth.",
            "Spend focused time improving one skill.",
        ),
        (
            ["independence", "luxury", "self-reliance"],
            "Enjoying what your own work has earned.",
            "Overworking, or comfort that depends on someone else.",
            "Treat yourself to something you earned.",
        ),
        (
            ["legacy", "family", "lasting wealth"],
            "Lasting security and family ties.",
            "Money troubles or family disputes over what is shared.",
            "Think about what you want to leave behind.",
        ),
        (
            ["study", "ambition", "new skill"],
            "A student's eagerness. Learn something practical.",
            "Procrastination or lack of focus.",
            "Start a course or read up on a practical subject.",
        ),
        (
            ["hard work", "routine", "reliability"],
            "Slow, steady and dependable work.",
            "Stuck in a rut, or bored by routine.",
            "Finish the dull task you keep postponing.",
        ),
        (
            ["nurturing", "practicality", "abundance"],
            "Practical care for home, body and money.",
            "Neglecting yourself while caring for others.",
            "Make your space a little more comfortable.",
        ),
        (
            ["wealth", "security", "discipline"],
            "Success built on discipline. A steady provider.",
            "Greed or stubbornness about money.",
            "Make one sensible long-term money decision.",
        ),
    ],
}


def _build() -> Dict[int, Dict]:
    cards: Dict[int, Dict] = {}
    number = 22
    for suit in SUITS:
        for rank, (keywords, upright, reversed_text, advice) in zip(
            RANKS, _CARDS[suit]
        ):
            cards[number] = {
                "name": f"{rank} of {suit}",
                "suit": suit,
                "keywords": keywords,
                "upright": upright,
                "reversed": reversed_text,
                "advice": advice,
            }
            number += 1
    return cards


MINOR_ARCANA: Dict[int, Dict] = _build()
