export function SvgIcon({ tree, filename, alt = "", size = 36, className = "" }) {
  const safeFilename = filename.endsWith(".svg") ? filename : `${filename}.svg`;
  return <img
    src={`/assets/images/masteries/${tree}/${safeFilename}`}
    alt={alt}
    width={size}
    height={size}
    loading="lazy"
    className={`inline-block h-auto max-w-full object-contain ${className}`.trim()}
  />;
}
