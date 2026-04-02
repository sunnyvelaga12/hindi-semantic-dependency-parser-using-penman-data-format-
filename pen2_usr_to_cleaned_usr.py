import sys
import os
import glob
import re
from wxconv import WXC  

def remove_relation_from_col9(parts, head_idx, rel_name):
    """Helper to remove a processed relation from the 9th column."""
    col9 = parts[8].strip()
    if col9 == '-':
        return
    rels = col9.split(',')
    target = f"{head_idx}:{rel_name}"
    new_rels = [r for r in rels if r != target]
    parts[8] = ','.join(new_rels) if new_rels else '-'

def process_segment(segment_lines, wx):
    """Processes a single isolated segment to prevent row-index overlap."""
    parsed_lines = []
    hash_count = 0
    
    # 1. Separate data from metadata (Filtering out WX and English hash lines)
    for line in segment_lines:
        if line.startswith('#'):
            hash_count += 1
            # Keep only the very first hash line (which contains the Hindi text)
            if hash_count == 1:
                parsed_lines.append(('meta', line))
        elif line.startswith('%') or line.startswith('<') or line.startswith('</'):
            parsed_lines.append(('meta', line))
        else:
            parts = line.split('\t')
            if len(parts) >= 9:
                parsed_lines.append(('data', parts))
            else:
                parsed_lines.append(('meta', line))

    # 2. Identify all complex nodes 
    complex_nodes = {}
    for t, parts in parsed_lines:
        if t == 'data':
            concept = parts[0]
            index = parts[1]
            if concept.startswith('[') and concept.endswith(']'):
                complex_nodes[index] = parts

    # 3. Find components pointing to complex nodes in column 9
    components = {}
    for idx, (t, parts) in enumerate(parsed_lines):
        if t == 'data':
            col9 = parts[8].strip()
            if col9 and col9 != '-':
                rels = col9.split(',')
                for rel in rels:
                    if ':' in rel:
                        head_idx, rel_name = rel.split(':', 1)
                        if head_idx in complex_nodes:
                            if head_idx not in components:
                                components[head_idx] = []
                            components[head_idx].append((idx, rel_name))

    nodes_to_remove = set()
    head_replacements = {} 

    # 4. Apply rules for complex concepts and determine new heads
    for head_idx, node_parts in complex_nodes.items():
        concept_type = node_parts[0].strip('[]').lower()
        node_dep = node_parts[4] 
        
        if 'conj' not in concept_type and 'disjunct' not in concept_type:
            nodes_to_remove.add(head_idx)
            
        if head_idx not in components:
            continue

        comps = components[head_idx]

        if 'span' in concept_type:
            new_head_idx = None
            for idx, rel_name in comps:
                if 'end' in rel_name:
                    new_head_idx = parsed_lines[idx][1][1]
            for idx, rel_name in comps:
                if 'begin' in rel_name:
                    parsed_lines[idx][1][4] = f"{new_head_idx}:k5" if new_head_idx else f"{head_idx}:k5"
                elif 'end' in rel_name:
                    parsed_lines[idx][1][4] = node_dep
                remove_relation_from_col9(parsed_lines[idx][1], head_idx, rel_name)
            if new_head_idx:
                head_replacements[head_idx] = new_head_idx

        elif 'meas' in concept_type:
            new_head_idx = None
            for idx, rel_name in comps:
                if 'unit' in rel_name:
                    new_head_idx = parsed_lines[idx][1][1]
            for idx, rel_name in comps:
                if 'count' in rel_name:
                    parsed_lines[idx][1][4] = f"{new_head_idx}:{rel_name}" if new_head_idx else f"{head_idx}:{rel_name}"
                elif 'unit' in rel_name:
                    parsed_lines[idx][1][4] = node_dep
                remove_relation_from_col9(parsed_lines[idx][1], head_idx, rel_name)
            if new_head_idx:
                head_replacements[head_idx] = new_head_idx

        elif 'spatial' in concept_type:
            new_head_idx = None
            for idx, rel_name in comps:
                if 'whole' in rel_name:
                    new_head_idx = parsed_lines[idx][1][1]
            for idx, rel_name in comps:
                if 'begin' in rel_name:
                    parsed_lines[idx][1][4] = f"{new_head_idx}:{rel_name}" if new_head_idx else f"{head_idx}:{rel_name}"
                elif 'whole' in rel_name:
                    parsed_lines[idx][1][4] = node_dep
                remove_relation_from_col9(parsed_lines[idx][1], head_idx, rel_name)
            if new_head_idx:
                head_replacements[head_idx] = new_head_idx

        elif 'nc' in concept_type or 'ne' in concept_type:
            new_head_idx = None
            for idx, rel_name in comps:
                if 'head' in rel_name or 'inside' in rel_name:
                    new_head_idx = parsed_lines[idx][1][1]
            for idx, rel_name in comps:
                if 'head' in rel_name or 'inside' in rel_name:
                    parsed_lines[idx][1][4] = node_dep
                else:
                    parsed_lines[idx][1][4] = f"{new_head_idx}:{rel_name}" if new_head_idx else f"{head_idx}:{rel_name}"
                remove_relation_from_col9(parsed_lines[idx][1], head_idx, rel_name)
            if new_head_idx:
                head_replacements[head_idx] = new_head_idx

        elif 'conj' in concept_type or 'disjunct' in concept_type:
            for idx, rel_name in comps:
                parsed_lines[idx][1][4] = f"{head_idx}:{rel_name}"
                remove_relation_from_col9(parsed_lines[idx][1], head_idx, rel_name)

        elif 'cp' in concept_type:
            new_head_idx = None
            for idx, rel_name in comps:
                if 'verbalizer' in rel_name:
                    new_head_idx = parsed_lines[idx][1][1]
            
            for idx, rel_name in comps:
                if 'kriyAmUla' in rel_name: 
                    parsed_lines[idx][1][4] = f"{new_head_idx}:{rel_name}" if new_head_idx else f"{head_idx}:{rel_name}"
                elif 'verbalizer' in rel_name:
                    parsed_lines[idx][1][4] = node_dep
                remove_relation_from_col9(parsed_lines[idx][1], head_idx, rel_name)
            
            if new_head_idx:
                head_replacements[head_idx] = new_head_idx

    # 5. Fix dangling pointers globally (Re-routing phase)
    for idx, (t, parts) in enumerate(parsed_lines):
        if t == 'data':
            col5 = parts[4].strip()
            if ':' in col5:
                dep_head, dep_rel = col5.split(':', 1)
                
                current_head = dep_head
                visited = set()
                while current_head in head_replacements and current_head not in visited:
                    visited.add(current_head)
                    current_head = head_replacements[current_head]
                
                if current_head != dep_head:
                    parsed_lines[idx][1][4] = f"{current_head}:{dep_rel}"

    # 6. Clean text and convert WX to Devanagari securely
    for idx, (t, parts) in enumerate(parsed_lines):
        if t == 'data':
            concept = parts[0]
            index = parts[1]
            
            if index in nodes_to_remove:
                continue
            
            # Skip WX conversion for variables starting with $
            if concept.startswith('$'):
                parsed_lines[idx][1][0] = re.sub(r'\(.*?\)', '', concept)
                continue
                
            if not (concept.startswith('[') and concept.endswith(']')):
                concept = re.sub(r'\(.*?\)', '', concept)
                chunks = re.split(r'([a-zA-Z]+)', concept)
                
                devanagari_concept = ""
                for chunk in chunks:
                    if re.match(r'^[a-zA-Z]+$', chunk):
                        try:
                            devanagari_concept += wx.convert(chunk)
                        except Exception:
                            devanagari_concept += chunk 
                    else:
                        devanagari_concept += chunk
                
                parsed_lines[idx][1][0] = devanagari_concept

    # 7. Reconstruct the output for this segment
    out = []
    for t, parts in parsed_lines:
        if t == 'data':
            if parts[1] in nodes_to_remove:
                continue
            out.append('\t'.join(parts))
        else:
            out.append(parts)

    return '\n'.join(out)

def process_usr_data(input_text):
    """Splits the full file into manageable segments to process individually."""
    wx = WXC(order='wx2utf', lang='hin')
    
    segments = []
    current_segment = []
    
    # Read text and chop it up by the </segment_id> boundaries
    for line in input_text.strip().split('\n'):
        current_segment.append(line)
        if line.strip() == '</segment_id>':
            segments.append(current_segment)
            current_segment = []
            
    if current_segment:
        segments.append(current_segment)
        
    processed_segments = []
    for seg_lines in segments:
        if not seg_lines: 
            continue
        processed_segments.append(process_segment(seg_lines, wx))
        
    return '\n'.join(processed_segments)

# ==========================================
# Command Line Execution
# ==========================================
if __name__== "__main__":
    if len(sys.argv) != 3:
        print("Usage: python script_name.py <input_file_or_folder> <output_file_path>")
        sys.exit(1)

    input_path = sys.argv[1]
    output_file = sys.argv[2]

    # Check if input is a single file or a directory
    if os.path.isfile(input_path):
        txt_files = [input_path]
    elif os.path.isdir(input_path):
        txt_files = glob.glob(os.path.join(input_path, '*.txt'))
    else:
        print(f"Error: '{input_path}' is not a valid file or directory.")
        sys.exit(1)

    if not txt_files:
        print(f"No files found to process.")
        sys.exit(1)

    print(f"Found {len(txt_files)} file(s) to process...")

    with open(output_file, 'w', encoding='utf-8') as outfile:
        for file_path in txt_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as infile:
                    input_data = infile.read()
                
                processed_data = process_usr_data(input_data)
                
                outfile.write(processed_data + '\n\n')
                
            except Exception as e:
                print(f"Error processing {os.path.basename(file_path)}: {e}")

    print(f"Processing complete! Check {output_file}.")