// Réduit une photo avant l'envoi (la limite de l'API est d'environ 4 Mo) et la convertit en JPEG.
export async function shrink(file) {
  if (!file.type.startsWith('image/')) throw new Error('Choisis une image (photo).')
  try {
    const bmp = await createImageBitmap(file)
    const k = Math.min(1, 1800 / Math.max(bmp.width, bmp.height))
    const c = document.createElement('canvas')
    c.width = Math.round(bmp.width * k)
    c.height = Math.round(bmp.height * k)
    c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height)
    const blob = await new Promise((res) => c.toBlob(res, 'image/jpeg', 0.88))
    if (blob) return new File([blob], 'photo.jpg', { type: 'image/jpeg' })
  } catch { /* on tente l'image d'origine */ }
  if (file.size > 3 * 1024 * 1024) throw new Error('Image trop lourde : prends-la en plus petit.')
  return file
}