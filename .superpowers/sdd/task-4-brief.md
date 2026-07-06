# Task Brief: Add ClosestPair Implementation — Chapter 8

**Goal:** Add the `ClosestPair` implementation that was declared in `divide_conquer.h` but never implemented.

**_FILE TO MODIFY_**
`tutorials/algorithms/chapter-08-divide-and-conquer.md` — insert after the existing `divide_conquer_impl.h` code block

**Edit:** After the closing `}  // namespace algo` and before `#endif // ALGO_DIVIDE_CONQUER_IMPL_H_`, insert:

```cpp
// ========== Closest Pair of Points (naive O(n log²n) version) ==========
// Full O(n log n) version requires maintaining y-sorted arrays across recursion.
// See ⭐⭐⭐ challenge for the complete implementation.

inline double Distance(const Point& a, const Point& b) {
  double dx = a.x - b.x;
  double dy = a.y - b.y;
  return std::sqrt(dx * dx + dy * dy);
}

inline double ClosestPairBruteForce(const std::vector<Point>& points,
                                     int left, int right) {
  double min_dist = std::numeric_limits<double>::max();
  for (int i = left; i < right; ++i) {
    for (int j = i + 1; j <= right; ++j) {
      min_dist = std::min(min_dist, Distance(points[i], points[j]));
    }
  }
  return min_dist;
}

inline double ClosestPairRec(std::vector<Point>& points,
                                int left, int right) {
  if (right - left + 1 <= 3) {
    return ClosestPairBruteForce(points, left, right);
  }

  int mid = left + (right - left) / 2;
  Point mid_point = points[mid];

  double dl = ClosestPairRec(points, left, mid);
  double dr = ClosestPairRec(points, mid + 1, right);
  double d = std::min(dl, dr);

  // Build strip: points within d of the mid vertical line
  std::vector<Point> strip;
  for (int i = left; i <= right; ++i) {
    if (std::abs(points[i].x - mid_point.x) < d) {
      strip.push_back(points[i]);
    }
  }

  // Sort strip by y-coordinate
  std::sort(strip.begin(), strip.end(),
            [](const Point& a, const Point& b) { return a.y < b.y; });

  // Check each point against next 7 in strip
  for (std::size_t i = 0; i < strip.size(); ++i) {
    for (std::size_t j = i + 1; j < strip.size() &&
                              (strip[j].y - strip[i].y) < d; ++j) {
      d = std::min(d, Distance(strip[i], strip[j]));
    }
  }

  return d;
}

inline double ClosestPair(std::vector<Point>& points) {
  std::sort(points.begin(), points.end(),
            [](const Point& a, const Point& b) { return a.x < b.x; });
  return ClosestPairRec(points, 0, static_cast<int>(points.size()) - 1);
}
```

**Verification:** The code block should be properly closed with ` ``` ` before the next Markdown heading.

**Commit message:**
```
fix(ch8): add ClosestPair implementation

Previously declared in divide_conquer.h but never implemented.
Adds naive O(n log²n) version; full O(n log n) is left as
⭐⭐⭐ challenge.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
```
