import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("dokka", Path(__file__).with_name("android-dokka-extractor.py"))
dokka = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dokka)


class DokkaMethods(unittest.TestCase):
    def test_release_row(self):
        # Dokka's 7.35.0 AmityChannelRepository row, with the linked types shortened.
        row = ("| [getChannels](get-channels.md) | [androidJvm]<br>"
               "fun [getChannels](get-channels.md)(): [AmityChannelQueryType](type.md)<br>"
               "fun [getChannels](get-channels.md)(channelIds: List&lt;String&gt;): Flowable&lt;List&lt;AmityChannel&gt;&gt; |")
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "index.md"
            page.write_text("# AmityChannelRepository\n\nclass AmityChannelRepository\n\n## Functions\n" + row)
            methods = dokka._parse_type_index(page)["members"]
        self.assertEqual([m["signature"] for m in methods], [
            {"parameters": [], "returns": "AmityChannelQueryType"},
            {"parameters": [{"name": "channelIds", "type": "List<String>"}], "returns": "Flowable<List<AmityChannel>>"},
        ])

    def test_deprecated_and_implicit_return(self):
        row = ("fun [~~accept~~](accept.md)(userId: String): Completable<br>"
               "fun [accept](accept.md)()<br>fun [accept](other.md)(): WrongType")
        self.assertEqual(dokka._member_signatures(row, "accept", "accept.md", "method"), [
            {"parameters": [{"name": "userId", "type": "String"}], "returns": "Completable"},
            {"parameters": [], "returns": None},
        ])

    def test_parameter_default_is_separate_from_type(self):
        sig = "fun [f](f.md)(label: String = &quot;),(&quot;, option: Int? = null): Boolean"
        self.assertEqual(dokka._member_signatures(sig, "f", "f.md", "method"), [{
            "parameters": [{"name": "label", "type": "String", "hasDefault": True},
                           {"name": "option", "type": "Int?", "hasDefault": True}],
            "returns": "Boolean",
        }])

    def test_defaults_on_release_accessor_and_mixed_parameters(self):
        self.assertEqual(dokka._member_signatures(
            "fun [getLocalCommentCount](count.md)(includePending: Boolean = false): Int",
            "getLocalCommentCount", "count.md", "method"), [{
                "parameters": [{"name": "includePending", "type": "Boolean", "hasDefault": True}],
                "returns": "Int",
            }])
        self.assertEqual(dokka._parameters(
            'key: @Named(value = "x=y") String, cb: (Int) -> Boolean={ it == 1 }, limit: Int=50'), [
                {"name": "key", "type": '@Named(value = "x=y") String'},
                {"name": "cb", "type": "(Int) -> Boolean", "hasDefault": True},
                {"name": "limit", "type": "Int", "hasDefault": True},
            ])

    def test_property_initializers_are_separate_from_declared_types(self):
        for modifier, tail, expected in [
            ("const val", "Int = 50", "Int"),
            ("val", "Long=0", "Long"),
            ("var", "String? = null", "String?"),
            ("val", 'Map&lt;String, Int&gt; = mapOf("a=b" to 1)', "Map<String, Int>"),
            ("val", '(Int) -&gt; Int = { it + 1 }', "(Int) -> Int"),
            ("val", '@Named(value = "x=y") String = "a=b"', '@Named(value = "x=y") String'),
        ]:
            with self.subTest(tail=tail):
                raw = f"{modifier} [value](value.md): {tail}<br>Property documentation"
                self.assertEqual(dokka._member_signatures(raw, "value", "value.md", "property"),
                                 [{"parameters": [], "returns": expected}])

    def test_callbacks_generic_commas_and_documentation(self):
        sig = "open fun [f](f.md)(map: Map&lt;String, Int&gt;, cb: (String, Int) -&gt; Unit): String?<br>Returns a string.<br/>fun example(): Int"
        self.assertEqual(dokka._member_signatures(sig, "f", "f.md", "method"), [{
            "parameters": [{"name": "map", "type": "Map<String, Int>"}, {"name": "cb", "type": "(String, Int) -> Unit"}],
            "returns": "String?",
        }])
        self.assertEqual(dokka._member_signatures("val [id](id.md): String?<br>Identifier", "id", "id.md", "property"),
                         [{"parameters": [], "returns": "String?"}])
        self.assertEqual(dokka._member_signatures("fun [set](set.md)(handler: Callback?)", "set", "set.md", "method"),
                         [{"parameters": [{"name": "handler", "type": "Callback?"}], "returns": None}])
        self.assertEqual(dokka._member_signatures("Example: fun f(): String", "f", "f.md", "method"), [])


if __name__ == "__main__":
    unittest.main()
