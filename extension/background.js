// Change this to your live link after you deploy.
const APP_URL = 'http://127.0.0.1:8000/'

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: 'check',
    title: 'Check this job message',
    contexts: ['selection'],
  })
})

chrome.contextMenus.onClicked.addListener(({ selectionText }) => {
  // The text goes after "#", which browsers never send to a server. The page
  // fills its box from it, and the person decides whether to press "Check".
  const hash = new URLSearchParams({ text: selectionText })
  chrome.tabs.create({ url: `${APP_URL}#${hash}` })
})
