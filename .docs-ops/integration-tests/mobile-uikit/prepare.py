"""Build the mobile consumer projects from the installation page's own code fences."""
import argparse
import re
from pathlib import Path
from textwrap import dedent

PAGE = Path(__file__).resolve().parents[3] / "uikit/getting-started/installation.mdx"


def snippet(page, fence):
    # Require a unique, labelled example. A renamed or deleted fence must fail CI.
    pattern = rf"^[ \t]*```{re.escape(fence)}[ \t]*\n(.*?)^[ \t]*```[ \t]*$"
    matches = re.findall(pattern, page, re.MULTILINE | re.DOTALL)
    if len(matches) != 1:
        raise ValueError(f"Expected one {fence} example; found {len(matches)}")
    return dedent(matches[0])


def write(root, name, contents):
    dest = root / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(contents, encoding="utf-8")


def android(root, page):
    write(root, "settings.gradle",
          "pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }\n"
          + snippet(page, "gradle settings.gradle") + "\ninclude ':app'\n")
    write(root, "build.gradle", """plugins {
    id 'com.android.application' version '8.6.1' apply false
    id 'org.jetbrains.kotlin.android' version '2.2.0' apply false
}
""")
    write(root, "gradle.properties", "android.useAndroidX=true\norg.gradle.jvmargs=-Xmx3g\n")
    write(root, "app/build.gradle",
          "plugins { id 'com.android.application'; id 'org.jetbrains.kotlin.android' }\n"
          "android { namespace 'example.quickstart' }\n" + snippet(page, "gradle app/build.gradle"))
    write(root, "app/src/main/java/example/quickstart/MyApplication.kt",
          "package example.quickstart\n\n" + snippet(page, "kotlin MyApplication.kt"))
    write(root, "app/src/main/AndroidManifest.xml",
          '<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
          '<application android:name=".MyApplication"/></manifest>\n')
    write(root, "app/src/main/res/values/strings.xml",
          '<resources><string name="amity_api_key">offline-example</string></resources>\n')


def react_native(root, page):
    write(root, "App.tsx", snippet(page, "tsx App.tsx"))
    write(root, "tsconfig.quickstart.json",
          '{"extends":"@react-native/typescript-config","compilerOptions":{"strict":true},"include":["App.tsx"]}\n')
    write(root, "install-uikit.sh", snippet(page, "bash install-uikit.sh"))
    write(root, "babel.config.js", snippet(page, "js babel.config.js"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=["android", "react-native"])
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    prepare = android if args.platform == "android" else react_native
    page = PAGE.read_text(encoding="utf-8").split("## Package Installation\n", 1)[1].split("\n## ", 1)[0]
    tab = "Android" if args.platform == "android" else "React Native"
    match = re.search(rf'^  <Tab title="{tab}">$(.*?)^  </Tab>', page, re.MULTILINE | re.DOTALL)
    if not match:
        parser.error(f"Missing {tab} tab under Package Installation")
    prepare(args.project, match.group(1))
