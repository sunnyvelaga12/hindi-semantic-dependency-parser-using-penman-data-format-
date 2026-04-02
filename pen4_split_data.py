import sys
import os
import random

def split_penman_data(input_file, train_ratio=0.8, dev_ratio=0.1, test_ratio=0.1, seed=42):
    # 1. Read the entire Penman file
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 2. Split into individual blocks (separated by blank lines)
    # Using strip() ensures we don't accidentally count empty whitespace as a graph
    blocks = [block.strip() for block in content.split('\n\n') if block.strip()]

    print(f"Total valid graphs found: {len(blocks)}")

    # 3. Shuffle the blocks randomly
    # We use a fixed seed (42) so that if you run this script again, 
    # you get the exact same split. This is crucial for consistent experiments!
    random.seed(seed)
    random.shuffle(blocks)

    # 4. Calculate exactly where to slice the list
    total = len(blocks)
    train_end = int(total * train_ratio)
    dev_end = train_end + int(total * dev_ratio)

    # 5. Slice the data into three lists
    train_blocks = blocks[:train_end]
    dev_blocks = blocks[train_end:dev_end]
    test_blocks = blocks[dev_end:]

    # 6. Helper function to save the lists to files
    output_dir = os.path.dirname(input_file)
    if not output_dir:
        output_dir = "."

    def write_blocks(filename, data_blocks):
        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n\n'.join(data_blocks) + '\n')
        print(f"Saved {len(data_blocks)} graphs to '{filepath}'")

    # 7. Write them out
    write_blocks('train.txt', train_blocks)
    write_blocks('dev.txt', dev_blocks)
    write_blocks('test.txt', test_blocks)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python split_data.py <input_penman_file>")
        sys.exit(1)

    input_path = sys.argv[1]
    
    if not os.path.exists(input_path):
        print(f"Error: File '{input_path}' not found.")
        sys.exit(1)

    split_penman_data(input_path)