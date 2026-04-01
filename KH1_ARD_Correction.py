import argparse
import os
import struct

from pathlib import Path

def required_length(nmin, nmax):
    class RequiredLength(argparse.Action):
        def __call__(self, parser, args, values, option_string=None):
            if not nmin <= len(values) <= nmax:
                msg = f'argument "{self.dest}" requires between {nmin} and {nmax} arguments'
                raise argparse.ArgumentTypeError(msg)
            setattr(args, self.dest, values)
    return RequiredLength

def main():
    prog = "KH1 ARD Correction"
    version = "1.0"
    author = "Some1fromthedark"
    parser = argparse.ArgumentParser()
    parser.add_argument("ard_file", help="Path to the ARD File to correct.")
    parser.add_argument("modified_files_directory", help="Path to the directory with the modified files.")
    parser.add_argument("-p", "--party", type=int, nargs="*", action=required_length(1, 3), default=[0, 1, 2], help="The party IDs (1 to 3 allowed). If the flag is absent, the value is [0, 1, 2] by default.")
    parser.add_argument("-o", "--output", default=None, help="Path to the output file. If flag is absent, no output file is created.")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enables logging additional information to the console.")
    
    args = parser.parse_args()
    
    ard_file = args.ard_file
    modified_dir = args.modified_files_directory
    party = args.party
    output_path = args.output
    verbose = args.verbose
    
    print(f"{prog} v{version}\n  by {author}\n")
    
    with open(ard_file, "rb") as f:
        ard_content = f.read()
        
    modified_dir_path = Path(modified_dir)
    modified_files = [file.name for file in modified_dir_path.iterdir()]
    print("MODIFIED FILES:")
    for file in modified_files:
        print(f"  {file}")
    print("")
        
    ard_size = len(ard_content)
    
    if ard_size < 4:
        raise Exception("ERROR: Invalid ARD File")
    
    section_count, = struct.unpack("<I", ard_content[:4])
    
    read_offset = 4
    if ard_size < read_offset + (section_count + 1) * 4:
        raise Exception("ERROR: Invalid ARD Header")
    
    ard_header_offsets = struct.unpack(f"<{section_count + 1}I", ard_content[read_offset:read_offset + (section_count + 1) * 4])
    
    filenames_offset = ard_header_offsets[5]
    filenames_size = ard_header_offsets[6] - filenames_offset if ard_header_offsets[6] <= ard_size else ard_size - filenames_offset
    
    filenames = []
    
    if filenames_size > 0:
        if ard_size < filenames_offset + filenames_size:
            raise Exception("ERROR: Missing filenames data")
        
        read_offset = filenames_offset
        files_count = filenames_size // 32
        for i in range(files_count):
            filename, = struct.unpack("<32s", ard_content[read_offset:read_offset + 32])
            filename = filename.strip(b"\0").decode("utf-8")
            filenames.append(filename)
            read_offset += 32

    print("ARD FILES:")
    for i, filename in enumerate(filenames):
        print(f"  {i:02d}: {filename}")
    if verbose:
        print("")

    for i in range(6, section_count):
        
        if verbose:
            print(f"FLAG {i - 6:02d}")
    
        flag_section_offset = ard_header_offsets[i]
        flag_section_size = ard_header_offsets[i + 1] - flag_section_offset if ard_header_offsets[i + 1] <= ard_size else ard_size - flag_section_offset
        
        if flag_section_size > 0:
            
            memory_map = {}
        
            if ard_size < flag_section_offset + flag_section_size:
                raise Exception("ERROR: Missing Flag Section Data")
            
            if flag_section_size < 4:
                raise Exception("ERROR: Invalid Flag Section header")
                
            flag_section_offsets_count, = struct.unpack("<I", ard_content[flag_section_offset:flag_section_offset + 4])
            
            if flag_section_offsets_count < 2:
                continue
            
            read_offset = flag_section_offset + 4
            flag_section_offsets = struct.unpack(f"<{flag_section_offsets_count + 1}I", ard_content[read_offset:read_offset + (flag_section_offsets_count + 1) * 4])
            
            entities_section_offset = flag_section_offset + flag_section_offsets[0]
            read_offset = entities_section_offset
            
            if ard_size < read_offset + 4:
                raise Exception("ERROR: Missing Entities Section header")
            
            entity_count, = struct.unpack("<I", ard_content[read_offset:read_offset + 4])
            read_offset += 4
            
            if len(party) < 3:
                party += [0xFF] * (3 - len(party))
            
            if verbose:
                print(f"  PARTY CHARACTER IDs: {party}")
            
            if verbose:
                print(f"  Entity Count: {entity_count}")
            
            if ard_size < read_offset + entity_count * 0x78:
                raise Exception("ERROR: Missing Entity Data")
            
            stored_type_0_start_index = -1
            stored_type_1_start_index = -1
            
            for j in range(entity_count):
                entity_offset = read_offset + j * 0x78
                character_id, = struct.unpack("<H", ard_content[entity_offset + 0x4C:entity_offset + 0x4E])
                entity_type, files_block_start_index, files_block_count = struct.unpack("<BBB", ard_content[entity_offset + 0x54:entity_offset + 0x57])
                model_file_index, moveset_file_index, entity_name = struct.unpack("<II16s", ard_content[entity_offset + 0x60:entity_offset + 0x78])
                entity_name = entity_name.decode("utf-8").strip("\0")
                
                if len(filenames) <= model_file_index:
                    raise Exception("ERROR: Invalid Model File specified")
                
                if len(filenames) <= moveset_file_index:
                    raise Exception("ERROR: Invalid Moveset File specified")
                
                model_file = filenames[model_file_index]
                moveset_file = filenames[moveset_file_index]
                
                if model_file in modified_files or moveset_file in modified_files:
                    
                    if model_file not in modified_files or moveset_file not in modified_files:
                        raise Exception("ERROR: If a file is modified, both the model file and moveset file should be in the modified directory even if it was not modified")
                    
                    model_size = 0
                    with open(os.path.join(modified_dir, model_file), "rb") as f:
                        model_contents = f.read()
                        model_size = len(model_contents)
                        if model_size % 0x80 != 0:
                            model_size += 0x80 - (model_size % 0x80)
                    
                    moveset_size = 0
                    with open(os.path.join(modified_dir, moveset_file), "rb") as f:
                        moveset_contents = f.read()
                        moveset_size = len(moveset_contents)
                        if moveset_size % 0x80 != 0:
                            moveset_size += 0x80 - (model_size % 0x80)
                    
                    buffer_size = model_size + moveset_size
                    if buffer_size % 0x40000 != 0:
                        buffer_size += 0x40000 - (buffer_size % 0x40000)
                    
                    files_block_count = buffer_size // 0x40000
                    
                    if output_path is not None:
                        ard_content = ard_content[:entity_offset + 0x56] + struct.pack("<B", files_block_count) + ard_content[entity_offset + 0x57:]
                
                if entity_type == 0:
                    if (files_block_start_index + files_block_count) > stored_type_0_start_index:
                        stored_type_0_start_index = files_block_start_index + files_block_count
                elif entity_type == 1:
                    if stored_type_1_start_index == -1:
                        stored_type_1_start_index = files_block_start_index
                    
                    files_block_start_index = stored_type_1_start_index
                    stored_type_1_start_index += files_block_count
                    
                buffer_ptr = files_block_start_index * 0x40000 + 0xFE0000
                buffer_size = files_block_count * 0x40000
                if entity_type == 0 or entity_type == 1 or entity_type == 4:
                    if buffer_ptr in memory_map:
                        raise Exception(f"ERROR: Memory Collision occurred at 0x{buffer_ptr:08x}")
                    memory_map[buffer_ptr] = {"entity_offset": entity_offset, "entity_type": entity_type, "size": buffer_size, "files": [model_file, moveset_file]}
                
                if verbose:
                    print(f"    ENTITY {j:02d}: {entity_name}")
                    print(f"      Entity Type:                  {entity_type}")
                    print(f"      Character ID:                 {character_id}")
                    print(f"      Model File:                   {filenames[model_file_index]}")
                    print(f"      Moveset File:                 {filenames[moveset_file_index]}")
                    print(f"      Entity Files Ptr:             0x{buffer_ptr:08x}")
                    print(f"      Entity Reported Buffer Size:  0x{buffer_size:08x}")
            
            if verbose:
                print("\n  Memory Map:")
            
            sorted_memory_addresses = sorted(list(memory_map.keys()))
            for j, entity_buffer_ptr in enumerate(sorted_memory_addresses):
                entity_info = memory_map[entity_buffer_ptr]
                collision = False
                tmp_buffer_ptr = entity_buffer_ptr
                for prev_buffer_ptr in sorted_memory_addresses[:j]:
                    prev_entity_info = memory_map[prev_buffer_ptr]
                    if tmp_buffer_ptr < prev_buffer_ptr + prev_entity_info["size"]:
                        collision = True
                        tmp_buffer_ptr = prev_buffer_ptr + prev_entity_info["size"]
                if collision:
                    if verbose:
                        print(f"    Collision occurred: Moving entity to 0x{tmp_buffer_ptr:08x}")
                    if tmp_buffer_ptr in memory_map:
                        memory_map[entity_buffer_ptr] = memory_map[tmp_buffer_ptr]
                        memory_map[tmp_buffer_ptr] = entity_info
                        sorted_memory_addresses[sorted_memory_addresses.index(tmp_buffer_ptr)] = entity_buffer_ptr
                    else:
                        memory_map.pop(entity_buffer_ptr)
                        memory_map[tmp_buffer_ptr] = entity_info
                    entity_buffer_ptr = tmp_buffer_ptr
                    sorted_memory_addresses[j] = entity_buffer_ptr
                    
                    if output_path is not None:
                        entity_offset = entity_info["entity_offset"]
                        
                        if entity_info["entity_type"] == 1:
                            ard_content = ard_content[:entity_offset + 0x55] + struct.pack("<B", stored_type_0_start_index) + ard_content[entity_offset + 0x56:]
                        else:
                            ard_content = ard_content[:entity_offset + 0x55] + struct.pack("<B", (entity_buffer_ptr - 0xFE0000) // 0x40000) + ard_content[entity_offset + 0x56:]
                    
                if verbose:
                    print(f"    0x{entity_buffer_ptr:08x}: Size: 0x{entity_info['size']:08x}")
                    for filename in entity_info["files"]:
                        print(f"      {filename}")
                
                prev_buffer_ptr = entity_buffer_ptr
            
            if verbose and i < section_count - 1:
                print("")
                
    if output_path is not None:
        with open(output_path, "wb") as f:
            f.write(ard_content)

if __name__ == "__main__":
    main()