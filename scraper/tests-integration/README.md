This folder contains integration tests, testing how the scraper behaves:

- with a real, minimal Kolibri channel (`7f744ce8d28b471eaf663abd60c92267`, which has
  one node of each main kind: video, exercise, document and HTML5 app)
- from end-to-end, by inspecting the ZIM it produced

They are targetted at being ran from scraper Docker image from Github workflow(s).
