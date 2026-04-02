# KH1_ARD_Correction
A Python script for updating the memory layout of KH1's entities by modifying ARD files.

Usage:
```
python KH1_ARD_Correction.py path/to/input.ard path/to/modified_directory -o path/to/output.ard
```

Running the script requires two positional arguments:
- The input ard to validate and modify
- The path to a directory with the modified files

If you want to save the modified ARD file, use the -o optional argument to specify the path to save the output file

There are additional optional arguments as well. You can view details for them by running
```
python KH1_ARD_Correction.py --help
```
