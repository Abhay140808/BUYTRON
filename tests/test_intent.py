import unittest

from shopping.intent import parse


class IntentTest(unittest.TestCase):
    def parse(self, text, **options):
        return parse(text.split(), **options)

    def test_contract(self):
        result = parse([])
        self.assertEqual(result, dict(query="", filters={}, confidence=0.0,
                                      pending=False, correction_pending=False,
                                      ambiguous=False,
                                      alternatives={}, soft_preferences={}))
        self.assertEqual(self.parse("A RED Shirt!")["query"], "red shirts")

    def test_streamed_correction(self):
        before = self.parse("red shirt")
        opened = self.parse("red shirt actually")
        repaired = self.parse("red shirt actually blue")
        self.assertEqual(before["filters"]["colour"], "red")
        self.assertTrue(opened["pending"])
        self.assertTrue(opened["correction_pending"])
        self.assertEqual(repaired["filters"], {"colour": "blue", "category": "shirts"})
        self.assertNotIn("red", repaired["query"])
        self.assertFalse(repaired["pending"])
        self.assertFalse(repaired["correction_pending"])
        self.assertEqual(self.parse("red shirt"), before)

    def test_connectors_and_multilingual_revision_cues_preserve_latest_colour(self):
        self.assertEqual(self.parse("my pick for the colour is navy")
                         ["filters"]["colour"], "navy")
        english = self.parse(
            "backpacks colour navy on second thought colour black", final=True)
        self.assertEqual(english["filters"],
                         {"category": "backpacks", "colour": "black"})
        hinglish = self.parse(
            "dress size M pehli baat ko update karo fit ke liye XS chahiye",
            final=True)
        self.assertEqual(hinglish["filters"],
                         {"category": "dresses", "size": "XS"})
        hindi = self.parse(
            "जैकेट रंग नेवी सोचकर मैंने फैसला बदला है रंग काला", final=True)
        self.assertEqual(hindi["filters"],
                         {"category": "jackets", "colour": "black"})
        negated = self.parse(
            "backpacks इस विकल्प को मत दिखाइए लाल रंग छटा काला ही चलेगी",
            final=True)
        self.assertEqual(negated["filters"],
                         {"category": "backpacks", "colour": "black"})

    def test_size_cues_accept_fit_and_devanagari_measurement_wording(self):
        self.assertEqual(self.parse("jeans fit ke liye 28 chahiye")
                         ["filters"]["size"], "28")
        self.assertEqual(self.parse("मुझे 28 माप में चाहिए")
                         ["filters"]["size"], "28")
        self.assertEqual(self.parse("jeans make the fit a size thirty two")
                         ["filters"]["size"], "32")
        self.assertEqual(self.parse(
            "running shoes one requirement I haven't told you: I'm shopping in a seven")
                         ["filters"]["size"], "7")
        budget_after_size = self.parse(
            "dress size L 2300 rupees se zyada nahi size L hai")
        self.assertEqual(budget_after_size["filters"],
                         {"category": "dresses", "size": "L", "max_price": 2300})

    def test_observed_public_dev_oops_repairs(self):
        colour = self.parse("black oops grey size M Urbanyx hooded sweatshirt")
        self.assertEqual(colour["filters"]["colour"], "grey")
        colour = self.parse("red oops navy bag pack Carrafel brand")
        self.assertEqual(colour["filters"], {
            "colour": "navy", "category": "backpacks", "brand": "carrafel",
        })
        size = self.parse("maroon size M oops XS Tanaro kurta max 1500")
        self.assertEqual(size["filters"]["size"], "XS")

    def test_negative_exclusions_resolve_to_later_positive_value(self):
        self.assertEqual(self.parse(
            "caps leave out beige in white please")
                         ["filters"]["colour"], "white")
        self.assertEqual(self.parse(
            "caps isko mat lena black rang navy rang mein")
                         ["filters"]["colour"], "navy")
        self.assertEqual(self.parse(
            "jeans isko mat lena size thirty size thirty four hai")
                         ["filters"]["size"], "34")
        self.assertEqual(self.parse(
            "jackets यह नहीं भूरा रंग रंग बेज हो")
                         ["filters"]["colour"], "beige")

    def test_explicit_only_replacement_keeps_corrected_slots(self):
        result = self.parse(
            "jackets size L brand Northweft ऊपर वाला cancel make it only Zentrail वाले")
        self.assertEqual(result["filters"], {
            "category": "jackets", "size": "L", "brand": "zentrail",
        })
        result = self.parse("dress size M ऊपर वाला cancel make it मेरा fit size XS")
        self.assertEqual(result["filters"], {"category": "dresses", "size": "XS"})

    def test_hinglish_budget_phrases_and_spoken_number_boundaries(self):
        self.assertEqual(self.parse(
            "mujhe grey Zentrail joggers satrah sau ke andar size M")
                         ["filters"]["max_price"], 1700)
        self.assertEqual(self.parse(
            "olive Urbanyx jacket size S dhai hazaar tak")
                         ["filters"]["max_price"], 2500)
        self.assertEqual(self.parse(
            "running shoes up to four thousand five hundred one more thing size 8")
                         ["filters"]["max_price"], 4500)
        self.assertEqual(self.parse("size L 500 se zyada nahi size L hai")
                         ["filters"]["max_price"], 500)

    def test_remaining_grouped_train_correction_cases(self):
        cases = (
            ("Ek kaam karo pitthu bag. Brand Zentrail. 700 rupaye se zyada nahi, "
             "Colour navy rakhna; Nahi ruko change karo: 1200 rupaye se zyada nahi",
             {"category": "backpacks", "brand": "zentrail", "colour": "navy",
              "max_price": 1200}),
            ("sandals size 8 company Strydo ₹1000 se upar nahi rang kala ho, "
             "रुकिए इसे बदल दीजिए सिर्फ़ Kudova का",
             {"category": "sandals", "size": "8", "brand": "kudova",
              "colour": "black", "max_price": 1000}),
            ("Track pants Rs 1700 max इससे ऊपर नहीं Colour नेवी चाहिए; "
             "ये नहीं चाहिए: size L Size S रखो Only Zentrail वाले",
             {"category": "track pants", "size": "S", "brand": "zentrail",
              "colour": "navy", "max_price": 1700}),
            ("jackets Only Northweft वाले Colour भूरा ₹3799 max Size L रखो; "
             "Actually बदल दो only Zentrail वाले",
             {"category": "jackets", "brand": "zentrail", "colour": "brown",
              "size": "L", "max_price": 3799}),
            ("jackets ₹4499 se upar nahi naap M hai; यह नहीं भूरा रंग; "
             "रंग बेज हो सिर्फ़ Urbanyx का",
             {"category": "jackets", "brand": "urbanyx", "colour": "beige",
              "size": "M", "max_price": 4499}),
            ("नेवी में show करो hoodies ₹1500 max Brand Urbanyx रखना; ये नहीं चाहिए: size XXL, "
             "Size M रखो",
             {"category": "hoodies", "brand": "urbanyx", "colour": "navy",
              "size": "M", "max_price": 1500}),
        )
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.parse(text, final=True)["filters"], expected)

    def test_correction_scope(self):
        result = self.parse("Pacevo blue shirt size M actually L sorry Loomsy")
        self.assertEqual(result["filters"], {
            "category": "shirts", "colour": "blue", "size": "L", "brand": "loomsy",
        })
        self.assertEqual(self.parse("shirt actually hoodie")["filters"],
                         {"category": "hoodies"})
        self.assertEqual(self.parse("blue not red")["filters"], {"colour": "blue"})
        self.assertEqual(self.parse("red shirt instead of blue")["filters"],
                         {"colour": "red", "category": "shirts"})
        self.assertEqual(self.parse("blue, instead of colour kala")["filters"],
                         {"colour": "black"})
        self.assertEqual(self.parse("blue, not black")["filters"], {"colour": "blue"})
        self.assertEqual(self.parse(
            "headphone brand Audora colour neela wait instead of colour kala "
            "budget limit tak 1349")["filters"], {
                "category": "headphones", "brand": "audora", "colour": "black",
                "max_price": 1349,
            })
        unresolved = self.parse("blue, instead of colour")
        self.assertTrue(unresolved["pending"])
        self.assertTrue(unresolved["correction_pending"])
        resolved = self.parse("blue, instead of colour kala")
        self.assertFalse(resolved["correction_pending"])
        self.assertEqual(self.parse("not red but blue")["filters"], {"colour": "blue"})

    def test_explicit_repair_preserves_unknown_lexical_replacement(self):
        prefix = "find a ceramic vase in celadon wait actually make that"
        before = self.parse(prefix)
        self.assertTrue(before["pending"])
        self.assertIn("celadon", before["query"].split())
        after = self.parse(prefix + " vermilion", final=True)
        self.assertFalse(after["pending"])
        self.assertEqual(after["filters"], {})
        self.assertEqual(set(after["query"].split()), {"ceramic", "vase", "vermilion"})

    def test_explicit_lexical_repair_retracts_a_known_filter(self):
        result = self.parse("Kesar Loom kurta size M in blue change that to ultramarine")
        self.assertEqual(result["filters"],
                         {"brand": "kesar loom", "category": "kurtas", "size": "M"})
        self.assertNotIn("blue", result["query"].split())
        self.assertIn("ultramarine", result["query"].split())
        self.assertFalse(result["pending"])

    def test_typed_and_chained_repairs_can_return_to_known_value(self):
        result = self.parse("headphones colour amethyst actually colour indigo")
        self.assertEqual(result["filters"], {"category": "headphones"})
        self.assertIn("indigo", result["query"].split())
        self.assertNotIn("amethyst", result["query"].split())
        result = self.parse("headphones in amethyst make that indigo make that black")
        self.assertEqual(result["filters"], {"category": "headphones", "colour": "black"})
        self.assertNotIn("amethyst", result["query"].split())
        self.assertNotIn("indigo", result["query"].split())

    def test_weak_or_incomplete_repair_does_not_guess_replacement(self):
        for text in ("blue headphones actually for my office",
                     "headphones in amethyst make that for my office",
                     "headphones in amethyst make that new"):
            with self.subTest(text=text):
                result = self.parse(text, final=True)
                self.assertTrue(result["pending"])
                self.assertNotIn("office", result["query"].split())
                self.assertNotIn("new", result["query"].split())

    def test_final_does_not_resolve_missing_evidence(self):
        for text in ("shirt under", "shirt size", "shirt extra", "shirt brand new",
                     "shirt not red", "shirt at most ₹", "navy and", "shirt i mean"):
            with self.subTest(text=text):
                partial = self.parse(text)
                self.assertTrue(partial["pending"])
                self.assertEqual(self.parse(text, final=True), partial)

    def test_late_price_and_price_correction(self):
        words = "black running shoes size UK 8 under ₹1,500 actually 1.2k".split()
        self.assertEqual(parse(words[:6])["filters"], {
            "colour": "black", "category": "running shoes", "size": "8",
        })
        self.assertTrue(parse(words[:7])["pending"])
        self.assertEqual(parse(words[:8])["filters"]["max_price"], 1500)
        self.assertEqual(parse(words, final=True)["filters"]["max_price"], 1200)
        self.assertEqual(self.parse("shirt no more than 999.50")["filters"]["max_price"],
                         999.5)
        self.assertNotIn("max_price", self.parse("shirt 999")["filters"])

    def test_composite_colours_and_alternatives(self):
        multicolour = self.parse("off white and navy blue t-shirt")
        self.assertEqual(multicolour["filters"], {"category": "t-shirts"})
        self.assertIn("off white and navy", multicolour["query"])
        self.assertEqual(self.parse("navy blue tee")["filters"],
                         {"category": "t-shirts", "colour": "navy"})
        self.assertEqual(self.parse("olive green jacket")["filters"],
                         {"category": "jackets", "colour": "olive"})
        for text in ("red or", "red or blue shirt", "red ya blue shirt", "red blue shirt"):
            with self.subTest(text=text):
                result = self.parse(text)
                self.assertTrue(result["ambiguous"])
                self.assertNotIn("colour", result["filters"])

    def test_unsupported_price_does_not_become_a_cap(self):
        for text in ("shirt under -100", "shirt under $50", "shirt under €40"):
            with self.subTest(text=text):
                result = self.parse(text, final=True)
                self.assertTrue(result["pending"])
                self.assertNotIn("max_price", result["filters"])

    def test_sizes(self):
        for text, value in (("shirt extra large", "XL"), ("shirt size 2XL", "XXL"),
                            ("jeans waist 32 actually 34", "34")):
            with self.subTest(text=text):
                self.assertEqual(self.parse(text)["filters"]["size"], value)

    def test_code_mixing(self):
        result = self.parse("mujhe laal shirt nahi neeli shirt chahiye 1500 se kam")
        self.assertEqual(result["filters"], {
            "colour": "blue", "category": "shirts", "max_price": 1500,
        })
        self.assertFalse(result["pending"])
        self.assertEqual(self.parse("मुझे काली kurta चाहिए ९०० तक")["filters"], {
            "category": "kurtas", "colour": "black", "max_price": 900,
        })

    def test_catalogue_aliases_and_exact_values(self):
        for wording, canonical in (
            ("t-shirt", "t-shirts"), ("bag pack", "backpacks"),
            ("wrist watch", "watches"), ("floaters", "sandals"),
            ("running sneakers", "running shoes"), ("casual shoes", "sneakers"),
            ("denims", "jeans"), ("headset", "headphones"), ("joggers", "track pants"),
        ):
            with self.subTest(wording=wording):
                self.assertEqual(self.parse(wording)["filters"], {"category": canonical})
        self.assertEqual(self.parse("Kesar Loom grey kurta")["filters"],
                         {"category": "kurtas", "brand": "kesar loom", "colour": "grey"})

    def test_unsupported_constraints_are_not_exact_filters(self):
        result = self.parse("Nike light blue shoes size EU 42", final=True)
        self.assertEqual(result["filters"], {})
        for term in ("nike", "light blue", "shoes", "eu 42"):
            self.assertIn(term, result["query"])
        self.assertEqual(self.parse("small backpack")["filters"], {"category": "backpacks"})
        self.assertEqual(self.parse("shirt size XXXL")["filters"], {"category": "shirts"})
        self.assertEqual(self.parse("Nike, actually Pacevo black runners")["filters"],
                         {"category": "running shoes", "brand": "pacevo", "colour": "black"})
        correction = self.parse("Pacevo tee, actually Nike", final=True)
        self.assertNotIn("brand", correction["filters"])
        self.assertNotIn("pacevo", correction["query"])
        self.assertIn("nike", correction["query"])

    def test_repair_cues_and_spoken_constraints(self):
        self.assertTrue(self.parse("wait")['pending'])
        result = self.parse("Audora, matlab Tikkra gold watch, no no, in silver")
        self.assertEqual(result["filters"], {"brand": "tikkra", "category": "watches",
                                             "colour": "silver"})
        self.assertNotIn("audora", result["query"])
        self.assertEqual(self.parse("sneakers das number")["filters"]["size"], "10")
        self.assertEqual(self.parse("jeans 32 waist")["filters"]["size"], "32")
        self.assertEqual(self.parse("wallet below forty five hundred")["filters"]["max_price"],
                         4500)
        self.assertEqual(self.parse("kurta saadhe teen hazaar tak")["filters"]["max_price"],
                         3500)

    def test_reviewed_draft_phrases_do_not_confuse_caps_and_price(self):
        result = self.parse("backpacks, only Urbanyx, cap it at 1199 rupees")
        self.assertEqual(result["filters"], {
            "category": "backpacks", "brand": "urbanyx", "max_price": 1199,
        })
        self.assertEqual(self.parse("hoodies, cap it at Rs. 999")["filters"], {
            "category": "hoodies", "max_price": 999,
        })

    def test_reviewed_hindi_aliases_and_numeric_corrections(self):
        self.assertEqual(self.parse("daudne ke joote")["filters"]["category"],
                         "running shoes")
        self.assertEqual(self.parse("topi")["filters"]["category"], "caps")
        self.assertEqual(self.parse("pitthu bag")["filters"]["category"], "backpacks")
        self.assertEqual(self.parse("white nahi, neele headphones")["filters"]["colour"], "blue")
        self.assertEqual(self.parse("budget aath sau ninyanve rupaye tak")
                         ["filters"]["max_price"], 899)
        self.assertEqual(self.parse("budget chaudah sau ninyanve rupaye tak")
                         ["filters"]["max_price"], 1499)
        self.assertEqual(self.parse("navy shirt budget Rs. 749 max hai actually ek aur requirement")
                         ["filters"]["max_price"], 749)
        self.assertEqual(self.parse("jeans size 36 nahi change karo 30 se size match")
                         ["filters"]["size"], "30")
        self.assertEqual(self.parse("Kudova ke navy sneakers size eight nahi six Rs. 3299 tak")
                         ["filters"]["size"], "6")
        corrected = self.parse("shirt size L, max Rs. 1699. Nahi, woh badal do: mera size XL hai")
        self.assertEqual(corrected["filters"]["size"], "XL")
        self.assertEqual(corrected["filters"]["max_price"], 1699)

    def test_grouped_v3_hindi_catalogue_category_and_colour_aliases(self):
        examples = {
            "पिट्ठू बैग बेज": {"category": "backpacks", "colour": "beige"},
            "टोपी भूरा": {"category": "caps", "colour": "brown"},
            "ड्रेस सुनहरा": {"category": "dresses", "colour": "gold"},
            "हेडफ़ोन स्लेटी": {"category": "headphones", "colour": "grey"},
            "हुडी मरून": {"category": "hoodies", "colour": "maroon"},
            "जैकेट नेवी": {"category": "jackets", "colour": "navy"},
            "जीन्स ऑलिव": {"category": "jeans", "colour": "olive"},
            "कुर्ता गुलाबी": {"category": "kurtas", "colour": "pink"},
            "दौड़ने के जूते रुपहला": {"category": "running shoes", "colour": "silver"},
            "सैंडल टैन": {"category": "sandals", "colour": "tan"},
            "शर्ट सफ़ेद": {"category": "shirts", "colour": "white"},
            "स्नीकर पीला": {"category": "sneakers", "colour": "yellow"},
            "टी-शर्ट नीला": {"category": "t-shirts", "colour": "blue"},
            "ट्रैक पैंट हरा": {"category": "track pants", "colour": "green"},
            "बटुआ काला": {"category": "wallets", "colour": "black"},
            "घड़ी लाल": {"category": "watches", "colour": "red"},
        }
        for phrase, expected in examples.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(self.parse(phrase)["filters"], expected)

    def test_prefixes_are_deterministic_and_confidence_is_bounded(self):
        words = "mujhe red shirt no blue shirt under 1 k".split()
        for end in range(len(words) + 1):
            result = parse(iter(words[:end]))
            self.assertEqual(result, parse(tuple(words[:end])))
            self.assertLessEqual(0.0, result["confidence"])
            self.assertLessEqual(result["confidence"], 1.0)


if __name__ == "__main__":
    unittest.main()
