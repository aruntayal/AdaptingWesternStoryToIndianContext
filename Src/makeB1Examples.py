import argparse
import json

from config import DATA

OUT = DATA / "Examples" / "b1_examples.json"

EXAMPLES = [
    {
        "story_id": "grimm_the_old_man_and_his_grandson",
        "setting_id": "S7",
        "adapted_title": "Dadaji and His Grandson",
        "adapted_text": (
            "There was once a very old man in a village in Uttar Pradesh, and everyone called him Dadaji. "
            "His eyes had grown dim, his ears dull of hearing, and his knees trembled. When he sat down to eat "
            "he could hardly hold the spoon, and he spilt the dal on the mat or let it run out of his mouth. "
            "His son and his son's wife were disgusted at this, so at last Dadaji had to sit in a corner near "
            "the chulha, and they gave him his food in an old clay bowl, and not even enough of it. He used to "
            "look towards the others with his eyes full of tears. Once, too, his trembling hands could not hold "
            "the bowl, and it fell to the ground and broke. The young wife scolded him, but he said nothing and "
            "only sighed. Then they bought him a battered tin bowl for a few rupees, and he had to eat out of "
            "that.\n\n"
            "They were sitting like this one day when their little grandson, four years old, began to gather "
            "bits of wood and a little mud together on the ground. ‘What are you doing there?’ asked his "
            "father. ‘I am making a little trough,’ answered the child, ‘like the one for our buffalo. "
            "Papa and Mummy can eat from it when I am big.’\n\n"
            "The man and his wife looked at each other for a while, and then they began to cry. They took Dadaji "
            "to the mat and seated him between them, and from that day he always ate with them, and nobody said "
            "a word if he spilt a little."
        ),
    },
    {
        "story_id": "andersen_the_real_princess",
        "setting_id": "S1",
        "adapted_title": "The True Rajkumari",
        "adapted_text": (
            "There was once a Rajkumar who wished to marry a rajkumari, but she must be a true rajkumari. He "
            "travelled through all the kingdoms of the land in the hope of finding such a lady, but there was "
            "always something wrong. Rajkumaris he found in plenty, but whether they were true rajkumaris he "
            "could not decide, for now one thing and now another seemed to him not quite right about the "
            "ladies. At last he returned to his palace quite cast down, because he wished so much to have a "
            "true rajkumari for his wife.\n\n"
            "One evening a fearful storm broke over the kingdom. It thundered and lightened, the monsoon rain "
            "poured down in torrents, and it was as dark as pitch. All at once there was a violent knocking at "
            "the palace gate, and the old Raja, the Rajkumar’s father, went out himself to open it.\n\n"
            "A young woman was standing outside. What with the rain and the wind she was in a sad condition: "
            "the water trickled down from her hair, and her dupatta and her clothes clung to her body. She said "
            "she was a true rajkumari.\n\n"
            "“Ah! we shall soon see that!” thought the old Rajmata. But she said not a word of what she "
            "meant to do. She went quietly into the guest chamber, took all the bedding off the bed, and laid "
            "three little peas on the bedstead. Over the peas she piled twenty gaddas, one upon another, and "
            "over the gaddas she spread twenty soft razais.\n\n"
            "On this bed the young woman was to pass the night.\n\n"
            "The next morning she was asked how she had slept. “Oh, very badly indeed!” she replied. "
            "“I have scarcely closed my eyes the whole night. I do not know what was in my bed, but there "
            "was something hard under me, and I am black and blue all over. It has hurt me so much!”\n\n"
            "Now it was plain that she must be a true rajkumari, since she had felt the three little peas "
            "through twenty gaddas and twenty razais. None but a true rajkumari could have such delicate "
            "skin.\n\n"
            "The Rajkumar accordingly made her his wife, being now sure that he had found a true rajkumari. "
            "The three peas were put away in the palace toshakhana, where they can still be seen, unless "
            "somebody has lost them.\n\n"
            "Was she not a lady of truly delicate feeling?"
        ),
    },
    {
        "story_id": "synthetic_b1_garage_sale",
        "setting_id": "S6",
        "source_title": "The Garage Sale",
        "source_provenance": "Written by Claude for this project; not a public-domain story. Used only as a B1 worked example, never in any evaluation or training set.",
        "source_text": (
            "Ellie Brooks had been planning the garage sale for two weeks. On Saturday morning she dragged a "
            "folding table to the end of the driveway, covered it with a checked cloth, and laid out everything "
            "her mother had agreed she could sell: three stuffed bears, a box of paperbacks, a lamp with a crooked "
            "shade, and a jar of pencils. She wrote a price on each thing in her neatest handwriting and put a "
            "pitcher of lemonade at the end for anyone who stopped. She needed twenty dollars. Her grandfather\u2019s "
            "birthday was on Tuesday, and she wanted to buy him the book of bird pictures he had been admiring in "
            "the window of the bookshop on Main Street.\n\n"
            "By ten o\u2019clock the neighbours were wandering past. Mrs. Pratt bought a bear for a dollar and said "
            "the lemonade was a bit sour. A boy from down the street haggled over the paperbacks until Ellie gave "
            "in at two dollars. By noon she had fifteen dollars and the cloth was nearly bare.\n\n"
            "Then her mother came out of the garage carrying an old record player in a worn brown case. "
            "\u201cThis was in the wrong box,\u201d she said. \u201cLet\u2019s get it out of the way. Put five dollars "
            "on it.\u201d\n\n"
            "Ellie did not look at it closely. A man walked up, Mr. Hollis from the corner house, who never smiled "
            "and always complained about the leaves from her family\u2019s tree landing on his lawn. He paid the five "
            "dollars without a word, tucked the case under his arm, and went home.\n\n"
            "That evening Ellie counted her money and found twenty dollars. She did a little dance in the "
            "kitchen. Then her mother went pale. \u201cThat record player was your grandfather\u2019s,\u201d she said. "
            "\u201cHe has been looking for it for years.\u201d\n\n"
            "The next morning, before breakfast, there was a knock at the door. Mr. Hollis stood on the porch "
            "holding the brown case. \u201cI saw a name scratched inside the lid,\u201d he said gruffly. \u201cThought "
            "someone would want it back.\u201d Ellie held out the five dollars, but he would not take them. He left "
            "before she could thank him."
        ),
        "adapted_title": "Pinki and Nanaji\u2019s Gramophone",
        "adapted_text": (
            "Pinki Gupta had been waiting two weeks for the Diwali safai. Every year the storeroom was emptied, "
            "and every year Mummy let the children keep the raddi money. This year Pinki needed one hundred and "
            "fifty rupees. Nanaji’s birthday fell on Tuesday, and his eyes had grown too weak for the small print "
            "of his old Ramcharitmanas. She wanted to buy him the big-print one from the Gita Press shop near the "
            "clock tower.\n\n"
            "On Saturday she tied the old newspapers into bundles, collected the empty bottles, a broken "
            "pressure-cooker lid and a bent table lamp, and stacked her outgrown comics on top. Then she sat on the "
            "step to wait.\n\n"
            "The kabadiwala came down the lane at eleven, calling “Raddi-wala! Purana saaman!” from his cycle. "
            "Rafiq chacha was a thin, unsmiling man who had bought the Guptas’ newspapers for twelve years and "
            "complained every time about the stairs. He hung his scale from the verandah hook. “Twelve rupees a "
            "kilo,” he said. “Fourteen,” said Pinki, watching the needle as Mummy had taught her. He grunted "
            "and wrote six kilos in his notebook. When the bottles and the iron were weighed too, she had seventy "
            "rupees.\n\n"
            "Then Mummy came out of the storeroom with an old gramophone in a cracked brown case. “This is only "
            "taking up space,” she said. “Put it with the iron.” Rafiq chacha turned it over once, weighed it "
            "with the rest, counted out eighty rupees without a word, tied the case onto his carrier and pedalled "
            "away.\n\n"
            "That evening Pinki counted her money twice: exactly one hundred and fifty rupees. She was dancing round "
            "the kitchen when Mummy stopped, the rolling pin still in her hand. “That gramophone was Nanaji’s,” "
            "she said. “From his wedding. He asked about it only last Holi.”\n\n"
            "Next morning, before anyone had had tea, there was a knock. Rafiq chacha stood at the door with the "
            "brown case. “There is a name written inside the lid,” he said. “This is not kabad.” Pinki held "
            "out his eighty rupees. He would not take them. Mummy would not let him leave empty-handed either, and "
            "pressed a box of Diwali mithai into his hands. He took it, grumbled that the stairs got worse every "
            "year, and was gone before Pinki could say thank you."
        ),
    },
    {
        "story_id": 'synthetic_b1_thanksgiving',
        "setting_id": 'S6',
        "source_title": 'The Carving Knife',
        "source_provenance": 'Written by Claude for this project; not a public-domain story. Used only as a B1 worked example, never in any evaluation or training set.',
        "source_text": (
            "Every November, Margaret Cole wrote her son the same short letter: dinner at four, the usual "
            "table, the usual pie. For three years Daniel had not answered. He had walked out of the family "
            "hardware store in Ohio the day his father called his music \u201ca hobby for children,\u201d and he had "
            "been playing in a bar band in Chicago ever since.\n\n"
            "This year the letter was different. \u201cYour father fell off the ladder in September,\u201d his mother "
            "wrote. \u201cHe is all right, but his hands shake now. He says he will carve the turkey anyway. He "
            "won\u2019t let anyone else do it.\u201d\n\n"
            "Daniel read it twice and put it in a drawer.\n\n"
            "On Thanksgiving morning the snow came early. The highway was slow, and by the time he turned "
            "into the gravel drive the windows were lit and the family was already sitting down. Through the "
            "glass he saw his father stand, pick up the carving knife, and set it down again because his "
            "hand would not keep still.\n\n"
            "His sister Amy saw Daniel first. She did not say anything; she just got up and opened the door. "
            "The room went quiet. His mother put her napkin to her mouth.\n\n"
            "His father looked at him for a long moment. Then he held out the knife, handle first.\n\n"
            "Daniel carved. He made a mess of the first slices, the way his father always said he would, and "
            "nobody mentioned it.\n\n"
            "When the pie came out they went round the table, as they always did, each saying what they were "
            "thankful for. Amy was thankful for her new job. His mother could not finish her sentence. "
            "Daniel said he was thankful for the drive.\n\n"
            "His father went last. He cleared his throat and looked at his plate.\n\n"
            "\u201cI\u2019m thankful the roads were clear,\u201d he said.\n\n"
            "The roads had not been clear. Everyone at the table knew exactly what he meant."
        ),
        "adapted_title": 'Papa\u2019s Daura',
        "adapted_text": (
            "Every year, a week before Chhath, Maa sent Manish the same short message: the ghat, the dates, "
            "the thekua she would make. For three years Manish had not answered. He had walked out of the "
            "family hardware shop in Ballia the day Papa called his singing \u201cnaach-gaana for idle boys,\u201d and "
            "he had been singing at weddings and stage shows in Delhi ever since.\n\n"
            "This year the message was different. \u201cYour Papa fell from the ladder in the shop in Bhado,\u201d Maa "
            "said. \u201cHe is all right, but his back is weak now. He says he will carry the daura to the ghat "
            "anyway. He won\u2019t let anyone else touch it.\u201d\n\n"
            "Manish listened to it twice and put the phone face down.\n\n"
            "On the day of the evening arghya the Chhath trains were packed to the doors. He stood most of "
            "the way from Delhi, and by the time he reached the Ganga ghat the sun was low and the family "
            "was already at the water. Through the crowd he saw Papa bend to lift the bamboo daura, heavy "
            "with sugarcane, fruit and thekua, and set it down again because his back would not "
            "straighten.\n\n"
            "His sister Rinki saw Manish first. She did not say anything; she just took his bag. Maa stood "
            "in the river with her hands folded and the end of her sari to her mouth.\n\n"
            "Papa looked at him for a long moment. Then he stepped back from the daura and nodded at it.\n\n"
            "Manish lifted it onto his head. He held it crooked at first, the sugarcane tipping, the way "
            "Papa always said he would, and nobody mentioned it.\n\n"
            "Next morning, after the dawn arghya, the family sat on the ghat steps sharing thekua, and the "
            "relatives asked each of them their news. Rinki had a new job at the bank. Maa could not finish "
            "her sentence. Manish said the train had been very crowded.\n\n"
            "Papa was asked last. He broke a thekua in half and looked at the river.\n\n"
            "\u201cTrain was on time this year,\u201d he said.\n\n"
            "No train is on time at Chhath. Everyone on the steps knew exactly what he meant."
        ),
    },
]


# Team approvals, kept here so a rerun with --force does not wipe them. Add one line per example
# when it has been read: "approved (<names>, <date>)".
REVIEWS = {
    "grimm_the_old_man_and_his_grandson": "approved (annotator_2)",
    "andersen_the_real_princess": "approved (annotator_2)",
    "synthetic_b1_garage_sale": "approved (annotator_2)",
    "synthetic_b1_thanksgiving": "approved (annotator_2)",
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if OUT.exists() and not a.force:
        raise SystemExit(f"{OUT} already exists (edit it directly, or use --force to overwrite)")
    rows = [{**e, "drafted_by": "Claude (draft)",
             "review": REVIEWS.get(e["story_id"], "draft: not yet read by the team")} for e in EXAMPLES]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT, "-", len(rows), "examples")


if __name__ == "__main__":
    main()
