# -*- coding: utf-8 -*-
from build_batch_d import paras, chapter_from_paragraphs, esc

def get_book_content(book):
    bid = book['id']
    fn = CONTENT.get(bid)
    if fn:
        return fn(book)
    return [chapter_from_paragraphs('Content', ['Content not available.'])]

CONTENT = {}

def reg(bid):
    def deco(fn):
        CONTENT[bid] = fn
        return fn
    return deco


@reg(2)
def content_aesop(book):
    intro = [
        "Aesop's Fables are among the most enduring works of world literature. Attributed to Aesop, a storyteller believed to have lived in ancient Greece around the 6th century BCE, these short tales use animals and everyday situations to convey moral lessons. For centuries they have been told to children and adults alike, teaching wisdom about character, prudence, kindness, and human nature.",
        "This selected edition presents a curated collection of well-known fables in clear English prose. Each fable is followed by its traditional moral. The texts are drawn from public domain translations and retellings, presented here for reading and reflection."
    ]
    fables = [
        ("The Tortoise and the Hare", [
            "A Hare was one day making fun of a Tortoise for being so slow upon his feet. \"Wait a bit,\" said the Tortoise; \"I'll run a race with you, and I'll wager that I win.\"",
            "\"Oh, well,\" replied the Hare, who was much amused at the idea, \"let's try and see\"; and it was soon agreed that the fox should set a course for them, and be the judge.",
            "When the time came both started off together, but the Hare was soon so far ahead that he thought he might as well have a rest: so down he lay and fell fast asleep. Meanwhile the Tortoise kept plodding on, and in time reached the goal. At last the Hare woke up with a start, and dashed on at his fastest, but only to find that the Tortoise had already won the race.",
            "Moral: Slow and steady wins the race."
        ]),
        ("The Boy Who Cried Wolf", [
            "A Shepherd-boy, who tended his flock not far from a village, used to amuse himself at times by crying out, \"Wolf! Wolf!\" Twice or thrice his trick succeeded. The whole village came running out to his assistance, only to be laughed at for their pains.",
            "At last, one day the Wolf came indeed. The Boy cried out in earnest. But his neighbors, supposing him to be at his old sport, paid no heed to his cries, and the Wolf devoured the sheep. So the Boy learned, when it was too late, that liars are not believed even when they tell the truth.",
            "Moral: Liars are not believed even when they speak the truth."
        ]),
        ("The Fox and the Grapes", [
            "A hungry Fox saw some fine bunches of Grapes hanging from a vine that was trained along a high trellis, and did his best to reach them by jumping as high as he could into the air. But it was all in vain, for they were just out of reach.",
            "So he gave up trying, and walked away with an air of dignity and unconcern, remarking, \"I thought those Grapes were ripe, but I see now they are quite sour.\"",
            "Moral: It is easy to despise what you cannot get."
        ]),
        ("The Ant and the Grasshopper", [
            "One bright day in late autumn a family of Ants were bustling about in the warm sunshine, drying out the grain they had stored up during the summer, when a starving Grasshopper, his fiddle under his arm, came up and humbly begged for a bite to eat.",
            "\"What!\" cried the Ants in surprise, \"haven't you stored anything away for the winter? What in the world were you doing all last summer?\"",
            "\"I didn't have time to store up any food,\" whined the Grasshopper; \"I was so busy making music that before I knew it the summer was gone.\"",
            "The Ants shrugged their shoulders in disgust. \"Making music, were you?\" they cried. \"Very well; now dance!\" And they turned their backs on the Grasshopper and went on with their work.",
            "Moral: There is a time for work and a time for play."
        ]),
        ("The Lion and the Mouse", [
            "A Lion was asleep in his lair, when a Mouse, not looking where he was going, ran over the mighty beast's nose and awakened him. The Lion clapped his paw upon the frightened little creature, and was about to make an end of him in a moment.",
            "\"Spare me!\" cried the little Mouse, \"and someday I will surely repay you.\" The Lion was much amused at the idea of so small a creature ever being able to help him. But he was generous and finally let the Mouse go.",
            "Some days later, while stalking his prey in the forest, the Lion was caught in the toils of a hunter's net. Unable to free himself, he filled the forest with his angry roaring. The Mouse knew the voice and quickly found the Lion struggling in the net. Running to one of the great ropes that bound him, she gnawed it until it parted, and soon the Lion was free.",
            "\"You laughed when I said I would repay you,\" said the Mouse. \"Now you see that even a Mouse can help a Lion.\"",
            "Moral: No act of kindness, no matter how small, is ever wasted."
        ]),
        ("The Dog and His Reflection", [
            "A Dog was crossing a plank bridge over a stream with a piece of meat in his mouth, when he happened to see his own reflection in the water. He took this for another dog with a piece of meat twice as big; so he let go of his own, and flew at the other dog to get the larger piece.",
            "But, of course, all that happened was that he got neither; for one was only a shadow, and the other was carried away by the current.",
            "Moral: Beware lest you lose the substance by grasping at the shadow."
        ]),
        ("The Crow and the Pitcher", [
            "A thirsty Crow found a Pitcher with some water in it, but so little was there that, try as she might, she could not reach it with her beak, and it seemed as though she would die of thirst within sight of the remedy.",
            "At last she hit upon a clever plan. She began dropping pebbles into the Pitcher, and with each pebble the water rose a little higher until at last it reached the brim, and the knowing bird was enabled to quench her thirst.",
            "Moral: Necessity is the mother of invention."
        ]),
        ("The Wolf in Sheep's Clothing", [
            "A Wolf resolved to disguise himself in order that he might prey upon a flock of sheep without fear of detection. So he clothed himself in a sheepskin, and slipped among the sheep when they were out at pasture.",
            "He completely deceived the shepherd, and when the flock was penned for the night he was shut in with the rest. But that very night as it happened, the shepherd, requiring a supply of mutton for the table, laid hands on the Wolf in mistake for a Sheep, and killed him with his knife on the spot.",
            "Moral: Appearances are deceptive."
        ]),
        ("The Town Mouse and the Country Mouse", [
            "A Country Mouse, a plain, sensible sort of fellow, was once visited by a former companion of his, who lived in a neighboring city. The Country Mouse put before his friend some fine peas, some carefully stored ears of corn, and a bit of cheese. The City Mouse nibbled at the simple fare, and then said with a sniff, \"My poor dear friend, how can you live in this dull hole? You should come to town with me and see how we live.\"",
            "So the two set off for the city that very evening. The City Mouse showed his friend into a grand dining room, where the remains of a magnificent feast lay upon the table. They were soon enjoying the delicious food, when suddenly the door opened and a servant entered with a dog at his heels. The mice fled in terror.",
            "When they had recovered their breath, the Country Mouse said, \"Goodbye, my friend. You may have rich food and fine things, but I prefer my plain peas and corn in peace and safety.\"",
            "Moral: Better a simple life in peace than luxury in fear."
        ]),
        ("The Fox and the Crow", [
            "A Crow had snatched a goodly piece of cheese out of a window, and flew with it into a high tree, intent on enjoying her prize. A Fox spied the dainty morsel and thus he planned his approaches.",
            "\"O Crow,\" said he, \"how beautiful are your wings! how bright your eye! how graceful your neck! Your beauty is without equal, fair bird. If only your voice is as sweet as your looks are fair, you should without doubt be called the Queen of Birds.\"",
            "The Crow, greatly flattered by this, opened her mouth to show the Fox the sweetness of her voice. Down fell the cheese, which the Fox snapped up.",
            "\"Thank you, Crow,\" said he. \"That was all I wanted. In exchange for your cheese I will give you a piece of advice for the future: Do not trust flatterers.\"",
            "Moral: Do not trust flatterers."
        ]),
        ("The Goose That Laid the Golden Eggs", [
            "A certain man had the good fortune to possess a Goose that laid him a Golden Egg every day. But dissatisfied with so slow an income, and thinking to seize the whole treasure at once, he killed the Goose; and cutting her open, found her just like any other goose.",
            "Thus, he neither got rich all at once, as he had hoped, nor enjoyed any longer the daily addition to his wealth.",
            "Moral: Much wants more and loses all."
        ]),
        ("The North Wind and the Sun", [
            "The North Wind and the Sun disputed as to which was the most powerful, and agreed that he should be declared the victor who could first strip a wayfaring man of his clothes.",
            "The North Wind first tried his power and blew with all his might, but the keener his blasts, the closer the Traveler wrapped his cloak around him, until at last, giving up all hope of victory, the Wind called upon the Sun to see what he could do.",
            "The Sun suddenly shone out with all his warmth. The Traveler no sooner felt his genial rays than he took off one garment after another, and at last, fairly overcome with heat, undressed and bathed in a stream that lay in his path.",
            "Moral: Persuasion is better than force."
        ]),
        ("The Bundle of Sticks", [
            "An old man on the point of death summoned his sons around him to give them some parting advice. He ordered his servants to bring in a faggot of sticks, and said to his eldest son: \"Break it.\"",
            "The son strained and strained, but with all his efforts was unable to break the Bundle. The other sons also tried, but none of them was successful.",
            "\"Untie the faggots,\" said the father, \"and each of you take a stick.\" When they had done so, he called out to them: \"Now, break,\" and each stick was easily broken. \"You see my meaning,\" said their father.",
            "Moral: Union gives strength."
        ]),
        ("The Milkmaid and Her Pail", [
            "A farmer's daughter had been out to milk the cows, and was returning to the dairy carrying her pail of milk upon her head. As she walked along, she fell a-musing after this fashion:",
            "\"The milk in this pail will provide me with cream, which I will make into butter and take to market to sell. With the money I will buy a number of eggs, and these, when hatched, will produce chickens, and by and by I shall have quite a large poultry-yard. Then I shall sell some of my fowls, and with the money which they will bring in I will buy myself a new gown, which I shall wear when I go to the fair; and all the young men will admire it, and come and make love to me, but I shall toss my head and have nothing to say to them.\"",
            "Forgetting all about the pail, and suiting the action to the word, she tossed her head. Down went the pail, all the milk was spilled, and all her fine castles in the air vanished in a moment!",
            "Moral: Do not count your chickens before they are hatched."
        ]),
        ("The Miser and His Gold", [
            "A Miser had buried his gold in a secret place in his garden. Every day he went to the spot, dug up the treasure and counted it piece by piece to make sure it was all there. He made so many trips that a Thief, who had been observing him, guessed what it was the Miser had hidden, and one night quietly dug up the treasure and made off with it.",
            "When the Miser discovered his loss, he was overcome with grief and despair. He groaned and cried and tore his hair. A passerby heard his cries and asked what had happened.",
            "\"My gold! O my gold!\" cried the Miser, wildly, \"someone has robbed me!\"",
            "\"Your gold! There in that hole? Why did you put it there? Why did you not keep it in the house where you could easily get it when you had to buy things?\"",
            "\"Buy!\" screamed the Miser angrily. \"Why, I never touched the gold. I couldn't think of spending any of it.\"",
            "The stranger picked up a large stone and threw it into the hole. \"If that is the case,\" he said, \"cover up that stone. It is worth just as much to you as the treasure you lost!\"",
            "Moral: A possession is worth no more than the use we make of it."
        ]),
    ]
    chapters = [chapter_from_paragraphs("Introduction", intro, "intro.xhtml")]
    for i, (title, body) in enumerate(fables, 1):
        chapters.append(chapter_from_paragraphs(title, body, f"fable-{i:02d}.xhtml"))
    chapters.append(chapter_from_paragraphs("About This Edition", [
        "This selection of Aesop's Fables is presented as part of the Pustaka NUAMLAH digital library. The stories are in the public domain and have been edited for clarity and readability for modern audiences.",
        "Aesop's fables remain relevant because they speak to timeless aspects of human behavior: pride, patience, honesty, foresight, and kindness. Readers of all ages can find wisdom in these simple but powerful tales."
    ], "about.xhtml"))
    return chapters
