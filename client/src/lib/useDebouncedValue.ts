import { useEffect, useState } from "react";

// Returns the value only after it has stopped changing for `delay` ms,
// so a search box sends one request when the user pauses instead of one per key.
export const useDebouncedValue = <T,>(value: T, delay = 300) => {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);

  return debounced;
};
