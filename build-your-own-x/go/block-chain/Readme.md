POW
- The blockchain needs a mechanism that makes block creation expensive but block verification cheap. That's exactly what PoW does.
- Imagine I give you this challenge: Find a number that, when appended to "Abel", produces a SHA256 hash that starts with four zeros. For solving this challenge we only have the brute force approach. Miners try out with different nonces and each nonce generates a different hash.
- Valid: Hash must be numerically smaller than a target value
- Mining Algorithm:

    nonce = 0

    while true:
        hash = SHA256(block_data + nonce)

        if hash < target:
            success
            break

        nonce++

