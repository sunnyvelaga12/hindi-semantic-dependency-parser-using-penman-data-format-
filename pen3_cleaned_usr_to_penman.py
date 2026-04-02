import sys
import os
import re

def get_var_generator():
    """Generates sequential alphabetical variables: a, b, c... z, aa, ab..."""
    def generator():
        i = 0
        while True:
            res = ""
            n = i + 1
            while n > 0:
                n, rem = divmod(n - 1, 26)
                res = chr(97 + rem) + res
            yield res
            i += 1
    return iter(generator())

def process_usr_to_penman(input_text):
    blocks = re.split(r'(<segment_id=.*?>)', input_text)
    
    output_blocks = []
    segment_id = None
    
    for block in blocks:
        block = block.strip()
        if not block:
            continue
            
        if block.startswith('<segment_id='):
            segment_id = re.search(r'<segment_id=(.*?)>', block).group(1)
            continue
            
        # At this point, `block` contains the content inside the segment
        lines = block.split('\n')
        snt_text = ""
        nodes = {}
        children = {}
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('%') or line.startswith('</'):
                continue
                
            # Extract sentence text
            if line.startswith('#'):
                if not snt_text:  
                    snt_text = line.lstrip('#').strip()
                continue
                
            # Parse data columns
            parts = line.split('\t')
            if len(parts) >= 5:
                raw_concept = parts[0].strip()
                node_id = parts[1].strip()
                dep_col = parts[4].strip()
                
                # Clean concept (e.g., 'बता_1-0_सकता_है_1' -> 'बता_1')
                clean_concept = raw_concept.split('-')[0]
                nodes[node_id] = clean_concept
                
                if dep_col != '-':
                    if ':' in dep_col:
                        head_id, rel = dep_col.split(':', 1)
                    else:
                        head_id, rel = dep_col, 'unknown'
                        
                    if head_id not in children:
                        children[head_id] = []
                    children[head_id].append((rel, node_id))

        # Generator for variables (a, b, c...) reset for each segment
        var_gen = get_var_generator()
        
        # NEW: Keep track of variables we've already generated to break cycles!
        generated_vars = {} 

        def dfs(current_id):
            # CYCLE PREVENTION: If we already visited this node, just return its variable
            if current_id in generated_vars:
                return generated_vars[current_id]
                
            var = next(var_gen)
            generated_vars[current_id] = var # Mark as visited and store the variable
            
            concept = nodes.get(current_id, f"UNKNOWN_{current_id}")
            res = f"({var} / {concept}~{current_id}"
            
            if current_id in children:
                for rel, child_id in children[current_id]:
                    if child_id in nodes:
                        res += f" :{rel} {dfs(child_id)}"
            res += ")"
            return res

        # Generate the Penman String
        penman_str = ""
        
        # Scenario 1: Standard intra-sentence root (points to '0')
        if '0' in children:
            main_rels = children['0']
            root_id = main_rels[0][1] 
            penman_str = dfs(root_id)
            
        # Scenario 2: Inter-sentential dependency (points to an external ID)
        else:
            external_heads = [h for h in children if h not in nodes and h != '0']
            if external_heads:
                ext_head = external_heads[0]
                ext_rel, root_id = children[ext_head][0]
                penman_str = f"(xNone / {ext_head} :{ext_rel} {dfs(root_id)})"
            else:
                penman_str = "(ERROR / No-Root-Found)"

        # Format Final Output Block
        if segment_id:
            out_lines = [
                f"# ::id {segment_id}",
                f"# ::snt {snt_text}",
                f"# ::tok {snt_text}",
                penman_str
            ]
            output_blocks.append('\n'.join(out_lines))
            segment_id = None 

    return '\n\n'.join(output_blocks)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python usr_to_penman.py <input_file> <output_file>")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]

    if not os.path.exists(input_file):
        print(f"Error: File '{input_file}' not found.")
        sys.exit(1)

    with open(input_file, 'r', encoding='utf-8') as f:
        input_data = f.read()

    penman_data = process_usr_to_penman(input_data)

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(penman_data + '\n')

    print(f"Successfully converted data to Penman format! Check '{output_file}'.")