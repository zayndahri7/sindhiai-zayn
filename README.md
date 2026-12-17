# SindhiAI Zayn · سنڌي اي آءِ زين

**v1.1.0** · Sindhi lettering for posters, invitations and alphabet charts in Gemini Tasks.

[Download the skill ZIP · زپ فائل ڊائونلوڊ ڪريو](dist/sindhiai-zayn-v1.1.0.zip?raw=true) · [Checksums](SHA256SUMS) · [One-prompt test](ONE_PROMPT_INSTALL.txt)

## سنڌي ۾ هدايتون

زپ فائل ڊائونلوڊ ڪريو. Gemini ۾ نئون Task کوليو، زپ فائل ڳنڍيو ۽ هي پيغام موڪليو.

> هي پيڪيج sindhiai-zayn جي نالي سان محفوظ ڪريو. سڀئي ۱۸ فائلون جيئن آهن تيئن رکو ۽ پنجن ئي فونٽن جي تصديق ڪريو.

پوءِ نئون Task کولي هي درخواست لکو.

> اجرڪ ۽ سنڌو درياهه سان هڪ خوبصورت پوسٽر ٺاهيو. رڳو ”سنڌي ثقافت“ سونهري اکرن ۾ لکو. ٻيو ڪو به متن شامل نه ڪريو.

جيڪڏهن فائل محفوظ نه ٿئي ته غلطيءَ جو پيغام ڏسو. فونٽ تبديل نه ڪريو.

## Install from the ZIP

1. Download the skill ZIP above. GitHub’s source archive also contains documentation and a notebook. Use the smaller skill package.
2. Attach the ZIP in a Gemini Task that supports saving skills and running Python. Send the request below.
3. Check that Gemini saved all 18 files and verified all five fonts. Start a new Task and try the Sindhi poster request above without attaching anything.

> Save the attached package as sindhiai-zayn. Preserve all 18 files. Stop before overwriting any existing version. Run python3 -B scripts/font_gate.py from the saved skill and report the result. Use only bundled fonts.

## Experimental link-only install

Copy the [installation prompt](ONE_PROMPT_INSTALL.txt) into a fresh Gemini Task. This requires access to GitHub during installation. Link-only installation is unverified. If the Task cannot fetch the ZIP, attach it manually. If security checks reject the package, stop and report the error.

## What runs locally in the Task

The image generator supplies artwork. Python renders the exact text with Pillow, RAQM, right-to-left layout and Sindhi language selection. The font check uses bundled resources offline. The rendering environment also needs NumPy, SciPy and fontTools. Review the result for spelling, dots, placement and cropping before printing.

The package includes Lateef Bold and ExtraBold, Scheherazade New Bold, Harmattan Bold and Mirza Bold. The five compressed font resources are decoded and checked against SHA-256 before rendering. [Font licenses](assets/licenses/) apply separately from the [code license](LICENSE).

[Previous GitHub snapshot](https://github.com/zayndahri7/sindhiai-zayn/tree/archive/pre-v1.1.0-5a3434f)
