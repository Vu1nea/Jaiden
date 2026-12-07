/** 'tree_nut' -> 'Tree nut' */
export function flagLabel(flag: string) {
  const words = flag.replace(/_/g, ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}
