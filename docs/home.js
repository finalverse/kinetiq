const copy = document.getElementById('copy');
copy.onclick = async () => {
  const code = document.querySelector('.shell code');
  try {
    await navigator.clipboard.writeText(code.textContent);
    copy.textContent = 'Copied';
  } catch {
    const range = document.createRange();
    range.selectNodeContents(code);
    getSelection().removeAllRanges();
    getSelection().addRange(range);
    copy.textContent = 'Selected · use Copy';
  }
};
KinetiqStudio(document.getElementById('studio'), KINETIQ_HEAD, {yaw:-.59, pitch:.09, zoom:1.87});
