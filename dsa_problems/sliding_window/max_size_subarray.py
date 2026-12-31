# Approach: Fixed-size sliding window with running state.
#          Compute first window sum once, then slide: subtract leftmost, add new rightmost.

# Data:
#   nums → input array
#   k → window size
#   current_sum → sum of the current window
#   max_sum → best window sum found so far
#   n → len(nums)

# Steps:
#   Step 1: current_sum = sum(nums[:k])  (sum of first window)
#           max_sum = current_sum         (first window is a valid candidate)
#           n = len(nums)

#   Between 1 and 2 — risks:
#     - If I initialize max_sum = 0 or -inf, the first window could be missed.
#       Seeding with current_sum guarantees it's considered.
#     - If k == n, the for loop never executes (range(k, n) is empty).
#       We return max_sum / k which equals the whole-array average. Correct.

#   Step 2: for r in range(k, n):
#             current_sum = current_sum - nums[r - k] + nums[r]
#             if current_sum > max_sum:
#               max_sum = current_sum

#   Between iterations — risks:
#     - Order of operations: must slide (subtract + add) FIRST, then compare.
#       If I compare before sliding, I'd compare a stale sum against max.
#     - Must do BOTH subtract and add. Missing either corrupts current_sum.
#     - nums[r - k] is the element leaving the window (was the leftmost).
#       nums[r] is the element entering (new rightmost).

#   Step 3: return max_sum / k

#   Risks:
#     - Must divide by k, NOT by a hardcoded number like 4.
#     - Division in Python 3 returns float automatically. No float() cast needed.

# Edge cases:
#   - k == 1: window is single element, max_sum = max value in array, returns max/1
#   - k == n: only one window (entire array), returns array_sum / n
#   - All negatives: max_sum stays negative, returned as float
#   - Single element: handled when k == n == 1

# Complexity:
#   Time: O(n) — single pass through array after O(k) first-window computation = O(n)
#   Space: O(1) — three scalar variables

def find_max_average(nums: list[int], k: int) -> float:

    l=0
    

    current_sum = sum(nums[:k])
    max_sum=current_sum     


    for r in range(k,len(nums)):
        current_sum = current_sum - nums[l] + nums[r]

        if current_sum>max_sum:
            max_sum=current_sum
        l=l+1

    return max_sum/k

if __name__ == "__main__":
    assert find_max_average([1, 12, -5, -6, 50, 3], 4) == 12.75
    assert find_max_average([5], 1) == 5.0
    assert find_max_average([0, 4, 0, 3, 2], 1) == 4.0
    assert find_max_average([-1, -2, -3, -4], 2) == -1.5
    assert find_max_average([7, 7, 7], 3) == 7.0
    print("All tests passed!")