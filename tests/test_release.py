"""Check the mod-specific publication boundaries before any external write."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from package import FILES
from nexus_page import canonical, missing_changelogs, prepared
from nexus_release import archive_version, checksum_for
from release_delivery import changelog_status
from release_notes import DESCRIPTION_LIMIT, file_description, section


class ReleaseTests(unittest.TestCase):
    def archive(self, extra=None, identifier='doodesch.cardvault'):
        (ROOT/'artifacts').mkdir(exist_ok=True)
        temporary=tempfile.TemporaryDirectory(dir=ROOT/'artifacts')
        self.addCleanup(temporary.cleanup)
        path=Path(temporary.name)/'mod.zip'
        with zipfile.ZipFile(path,'w') as stream:
            for name in FILES:
                data=json.dumps({'id':identifier,'entry':'MT2CardVault.dll','version':'0.1.0'}) if name=='mod.json' else 'fixture'
                stream.writestr('doodesch.cardvault/'+name,data)
            if extra:stream.writestr(extra,'private fixture')
        return path

    def test_exact_player_archive(self):
        self.assertEqual(archive_version(self.archive(),'cardvault'),'0.1.0')

    def test_private_or_unexpected_file_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'inventory'):
            archive_version(self.archive('doodesch.cardvault/connection.bin'),'cardvault')

    def test_path_escape_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'Unsafe ZIP'):
            archive_version(self.archive('../connection.bin'),'cardvault')

    def test_other_plugin_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'manifest'):
            archive_version(self.archive(identifier='other.mod'),'cardvault')

    def test_changelog_has_exact_release(self):
        version=json.loads((ROOT/'mod.json').read_text())['version']
        notes=section((ROOT/'CHANGELOG.md').read_text(encoding='utf-8'),'cardvault',version)
        self.assertRegex(notes,r'^### (Added|Changed|Fixed|Removed)$|\n### (Added|Changed|Fixed|Removed)\n')

    def test_changelog_lead_fits_the_nexus_description(self):
        version=json.loads((ROOT/'mod.json').read_text())['version']
        notes=section((ROOT/'CHANGELOG.md').read_text(encoding='utf-8'),'cardvault',version)
        self.assertLessEqual(len(file_description(notes,version)),DESCRIPTION_LIMIT)
        for bad in ('### Added\n\n- A card.','- A card.','x'*(DESCRIPTION_LIMIT+1)+'\n\n- A card.'):
            with self.assertRaises(ValueError):file_description(bad,version)

    def test_changelog_readback_is_html_encoded(self):
        rows=['Added','Under Mods... &gt; Settings.','It&#39;s &quot;new&quot;.']
        expected='Added\n\n- Under Mods... > Settings.\n- It\'s "new".'
        self.assertEqual(changelog_status({'0.2.0':rows},'0.2.0',expected),'confirmed')
        with self.assertRaisesRegex(ValueError,'different text'):
            changelog_status({'0.2.0':['Other']},'0.2.0',expected)

    def test_listing_survives_the_nexus_round_trip(self):
        summary,text=prepared(ROOT/'listing')
        self.assertNotIn('[',summary)
        stored='\n<br />'.join(text.replace("'",'&#39;').splitlines())
        self.assertEqual(canonical(stored),canonical(text))
        self.assertNotEqual(canonical(stored),canonical(text+'\nmore'))

    def test_only_missing_changelogs_are_added(self):
        text='# Changelog\n\n## 0.2.0\n\n- **New** thing.\n\n## 0.1.0\n\n- First.\n'
        found=missing_changelogs('multiplayer',text,['0.2.0','0.1.0','0.0.9'],{'0.1.0':['- First.']})
        self.assertEqual(found,{'0.2.0':'- New thing.'})

    def test_checksum_must_be_unambiguous(self):
        line='a'*64+'  mod.zip\n'
        with self.assertRaisesRegex(ValueError,'exactly one'):
            checksum_for(line+line,'mod.zip')


if __name__=='__main__':unittest.main()
