# Medical Bill Fighter

**Got a medical bill that looks too high? Check it before you pay.**

This is an add-on (a "skill") for Claude, the AI assistant. You give it your bill and your insurance statement. It looks for problems and helps you push back. It's made for bills and insurance in the United States.

## What you get

- **A list of problems**, such as a charge that appears twice, a payment that's missing, or a bill asking for more than your insurer says you owe
- **A phone script**, so you know what to say when you call
- **Letters ready to fill in**, to the doctor or hospital, or to your insurer
- **Other ways to pay less**, such as financial help from the hospital or a payment plan, even if your bill is correct

## What you need

1. **An itemized bill.** This lists every charge on its own line. If yours only shows a total, call the billing office and say: *"Please send me a fully itemized bill."*
2. **Your Explanation of Benefits (EOB).** This is the statement from your insurer showing what it paid and what you owe. Look in your insurer's website or app. No insurance? You can still check the bill.
3. **Receipts** for anything you've already paid.

A PDF or a clear photo of each is fine.

## Set it up (one time)

You need a Claude account. These steps follow Claude's help pages as of December 2026. Menus change, so see [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) if yours look different.

1. In Claude, open **Settings**, then **Capabilities**, and turn on **Code execution and file creation** (it may be called **Create and edit files**).
2. On your computer, find the folder `medical-bill-fighter` (it's inside the `skills` folder). Right-click it and choose **Compress to ZIP file** (Windows) or **Compress** (Mac).
3. In Claude, click **Plugins** in the sidebar, then **Add**, then **Upload plugin**, and pick the ZIP file. If you see **Customize** instead, go to **Customize**, **Skills**, **+**, **Create skill**, **Upload a skill**.
4. Make sure the skill is switched on.

On a work account, your administrator may need to allow this.

## Use it

Start a new chat, attach your bill and EOB, and type:

> Can you check this medical bill for me?

Claude will show you what it read from your documents. **Compare that with the originals** and fix anything wrong. Then it checks the bill and writes your script and letters.

## Reading your results

Every flag is a possible discrepancy, not a confirmed billing mistake. An insurance statement (EOB) is not always the final amount you owe, and a difference between it and your bill can have an innocent cause, such as a later adjustment. Only the provider or insurer can confirm an error.

- **Numbers don't agree:** two figures conflict. Ask for an explanation or a correction.
- **Needs an explanation:** it might be fine. For example, two identical X-rays could be a mistake, or you might really have had two.

Each flag lists the exact line behind it (which document, line, date, code and amount), so you can check it against your papers before you call.

Fill in any spot marked `[BLANK]` before sending a letter. When you call, write down the date, the person's name and the reference number.

## Before you rely on it

- It can't know what happened during your visit, and it can misread a document. You make the final call.
- It isn't legal or medical advice.
- Nothing is sent for you. You decide what to send and when.
- Appeals have deadlines, so don't wait. The date on your insurer's notice counts.
- This is a new tool. It has been tested on made-up bills, but not yet on real PDFs or photos.

## Your privacy

Your bill contains health information, and you're sharing it with Claude when you attach it. You can black out your name, address and ID numbers first, and write them into the letters yourself.
