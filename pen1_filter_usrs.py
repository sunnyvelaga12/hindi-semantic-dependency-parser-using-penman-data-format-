import os
import sys
import re

def filter_usr_data(input_folder, output_file):
    # Regex to capture everything between <segment_id=...> and </segment_id>
    segment_pattern = re.compile(r'(<segment_id=.*?>.*?</segment_id>)', re.DOTALL)
    
    kept_segments = []
    removed_count = 0
    
    # Check if input folder exists
    if not os.path.isdir(input_folder):
        print(f"Error: The directory '{input_folder}' does not exist.")
        sys.exit(1)

    # Process every file in the folder
    for filename in os.listdir(input_folder):
        file_path = os.path.join(input_folder, filename)
        
        # Skip subdirectories
        if not os.path.isfile(file_path):
            continue
            
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Find all USR segments in the current file
        segments = segment_pattern.findall(content)
        
        for segment in segments:
            lines = segment.strip().split('\n')
            keep_segment = True
            
            for line in lines:
                line = line.strip()
                # Skip XML tags, comments, and discourse markers
                if not line or line.startswith('<') or line.startswith('#') or line.startswith('%'):
                    continue
                
                # Split by tab (USR format strictly uses tabs for columns)
                cols = line.split('\t')
                
                # Ensure the row has enough columns
                if len(cols) > 4:
                    dep_col = cols[4].strip()  # 4th index = 5th visual column
                    
                    # Normal dependencies look like "15:k2" or "0:main".
                    # External dependencies look like "Geo_ncert_10stnd_1ch_0003a.8:rcelab".
                    # If it's not "-" and contains a "." (or isn't a simple number before the colon):
                    if dep_col != '-':
                        head_id = dep_col.split(':')[0]
                        if not head_id.isdigit():  # It has letters/dots, meaning it's external
                            keep_segment = False
                            break
                            
            if keep_segment:
                kept_segments.append(segment)
            else:
                removed_count += 1
                
    # Write the retained segments to the combined output file
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(kept_segments) + '\n')
        
    print(f"Done! Processed all files in '{input_folder}'.")
    print(f"Removed {removed_count} segments containing inter-sentential dependencies.")
    print(f"Saved {len(kept_segments)} valid segments to '{output_file}'.")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python filter_usrs.py <input_folder_path> <output_file_path>")
        sys.exit(1)
        
    input_dir = sys.argv[1]
    output_path = sys.argv[2]
    
    filter_usr_data(input_dir, output_path)