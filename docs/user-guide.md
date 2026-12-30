# User guide

**English** · [Français](fr/user-guide.md) · [Español](es/user-guide.md) · [Italiano](it/user-guide.md) · [Deutsch](de/user-guide.md)

This guide is for the people who read their feeds in FreshRSS. Your administrator gives you its
address.

FreshRSS collects the news of the websites you follow, through their RSS or Atom feed. You read
everything in one place, in the browser or in an app.

## Sign in

Open the address your administrator gave you. You go to the sign-in page of your company. Use
your usual company account and password.

FreshRSS has no password of its own for the browser. When your company password changes,
nothing changes in FreshRSS: your feeds stay where they are.

Your account is created at the first sign-in. After 8 hours without activity, you sign in
again. After 7 days, you sign in again in any case.

If the sign-in page refuses a correct password, your account may not be allowed. Ask your
administrator. A new access can take up to 5 minutes to work.

## Add a feed

Click **Subscription management**, then **Add a feed or category**. Paste the address of the
website or of its feed. FreshRSS finds the feed on most websites.

Group your feeds in categories. A category shows the articles of all its feeds together.

FreshRSS checks your feeds for new articles on a schedule set by your administrator: every 15,
30 or 60 minutes.

## Read the full article

Some websites put only the start of the article in their feed. You can ask FreshRSS to fetch
the full text from the website:

1. Open **Subscription management** and click the gear of the feed.
2. Open **Advanced**.
3. In **Article CSS selector on original website**, type the CSS selector of the article text
   on that website. The preview button next to the field shows the result.
4. Save.

The selector is different for every website. Your browser shows it: right-click the article
text, choose **Inspect**, and look for the block that holds the whole text.

Your FreshRSS administrator can also install and enable the **Af_Readability** extension. It
fetches the full text with no selector. Ask them to turn it on for the feed.

New articles then come in full. For the articles already received, open the feed settings and
reload the feed.

## Mobile and desktop apps

Apps like NetNewsWire, Reeder or ReadYou cannot use the company sign-in page. They use an API
password instead:

1. In FreshRSS, open **Settings**, then **Profile**.
2. Set an **API password** and save.
3. In the app, choose FreshRSS or Google Reader API. Give the address below, your login name
   and the API password.

- Google Reader API: `https://<address>/api/greader.php`
- Fever API: `https://<address>/api/fever.php`

If the profile has no API password field, your administrator has turned off the apps.

When your access to FreshRSS is removed, the apps stop working too.

## Privacy

Your feeds and the articles you read are stored on the server of your company. The FreshRSS
administrators can see the list of users. Each user sees only their own feeds.
