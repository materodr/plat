# Renumbering of 2026-12-19

On 2026-12-19 the owner had the COR and PCR requirements renumbered three times, as one-time exceptions, and on 2026-12-20 had the PCR requirements split into HLPRs and LLPRs, and the LLPRs merged and renumbered once more:

- the first pass (issue #6) removed the deleted requirements copied from `materodr/pitangas_plot` and renumbered the others in the order of their old numbers;
- the second pass (issue #8) removed the requirements that issue #8 deleted, about the test matrix file and its pull requests, and did the same;
- the third pass (issue #10) numbered the requirements in the order of their files: in each file the first requirement is 1 and each next one goes up by one. A range that no longer names consecutive numbers was rewritten as the list of the same requirements.
- the split (issue #20) moved every active PCR requirement into `high_level_process_requirements.md` (HLPR) or `low_level_process_requirements.md` (LLPR), numbered in the order of the new files. The PCRs deleted after the third pass (PCR-00021, PCR-00047, PCR-00048, PCR-00063) were not carried over.
- the merge (issue #24) merged the LLPRs that were pieces of one obligation into one rule each, removed the merged ones and the deleted ones, and numbered the 60 left in the order of their file. The "Now" column names the rule that a merged one went into.

The rules on deleted IDs stay in force, and later deletions keep their IDs (LLPR-00055).

The table maps each ID as it was before the first pass, as issues, pull requests and commits before issue #6 name it, to its ID after the first pass (issues #6 to #8), after the second pass (issues #8 to #10), after the third pass (issues #10 to #20), after the split (issues #20 to #24) and now.

| Original ID | After the first pass | After the second pass | After the third pass | After the split | Now |
|---|---|---|---|---|---|
| COR-00001 | COR-00001 | COR-00001 | COR-00001 | COR-00001 | COR-00001 |
| COR-00002 | COR-00002 | COR-00002 | COR-00002 | COR-00002 | COR-00002 |
| COR-00003 | COR-00003 | COR-00003 | COR-00003 | COR-00003 | COR-00003 |
| COR-00004 | COR-00004 | COR-00004 | COR-00004 | COR-00004 | COR-00004 |
| COR-00005 | COR-00005 | COR-00005 | COR-00005 | COR-00005 | COR-00005 |
| COR-00006 | COR-00006 | COR-00006 | COR-00006 | COR-00006 | COR-00006 |
| COR-00007 | COR-00007 | COR-00007 | COR-00007 | COR-00007 | COR-00007 |
| COR-00008 | COR-00008 | COR-00008 | COR-00009 | COR-00009 | COR-00009 |
| COR-00009 | COR-00009 | COR-00009 | COR-00010 | COR-00010 | COR-00010 |
| COR-00010 | COR-00010 | COR-00010 | COR-00011 | COR-00011 | COR-00011 |
| COR-00011 | COR-00011 | COR-00011 | COR-00012 | COR-00012 | COR-00012 |
| COR-00012 | COR-00012 | COR-00012 | COR-00013 | COR-00013 | COR-00013 |
| COR-00013 | COR-00013 | COR-00013 | COR-00015 | COR-00015 | COR-00015 |
| COR-00014 | COR-00014 | COR-00014 | COR-00016 | COR-00016 | COR-00016 |
| COR-00015 | COR-00015 | COR-00015 | COR-00017 | COR-00017 | COR-00017 |
| COR-00016 | COR-00016 | COR-00016 | COR-00018 | COR-00018 | COR-00018 |
| COR-00017 | COR-00017 | COR-00017 | COR-00019 | COR-00019 | COR-00019 |
| COR-00018 | COR-00018 | COR-00018 | COR-00020 | COR-00020 | COR-00020 |
| COR-00019 | COR-00019 | COR-00019 | COR-00021 | COR-00021 | COR-00021 |
| COR-00020 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| COR-00021 | COR-00020 | COR-00020 | COR-00008 | COR-00008 | COR-00008 |
| COR-00022 | COR-00021 | COR-00021 | COR-00014 | COR-00014 | COR-00014 |
| COR-00023 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| COR-00024 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| COR-00025 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| COR-00026 | COR-00022 | COR-00022 | COR-00022 | COR-00022 | COR-00022 |
| COR-00027 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| COR-00028 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00001 | PCR-00001 | PCR-00001 | PCR-00001 | LLPR-00015 | LLPR-00008 |
| PCR-00002 | PCR-00002 | PCR-00002 | PCR-00002 | LLPR-00016 | LLPR-00009 |
| PCR-00003 | PCR-00003 | PCR-00003 | PCR-00003 | LLPR-00017 | removed (merged into LLPR-00009) |
| PCR-00004 | PCR-00004 | PCR-00004 | PCR-00004 | LLPR-00001 | LLPR-00001 |
| PCR-00005 | PCR-00005 | PCR-00005 | PCR-00006 | LLPR-00018 | removed (merged into LLPR-00009) |
| PCR-00006 | PCR-00006 | PCR-00006 | PCR-00009 | LLPR-00003 | LLPR-00002 |
| PCR-00007 | PCR-00007 | PCR-00007 | PCR-00010 | LLPR-00010 | LLPR-00006 |
| PCR-00008 | PCR-00008 | PCR-00008 | PCR-00011 | LLPR-00004 | removed (merged into LLPR-00002) |
| PCR-00009 | PCR-00009 | PCR-00009 | PCR-00012 | LLPR-00011 | removed (merged into LLPR-00006) |
| PCR-00010 | PCR-00010 | PCR-00010 | PCR-00013 | LLPR-00012 | LLPR-00007 |
| PCR-00011 | PCR-00011 | PCR-00011 | PCR-00015 | LLPR-00014 | removed (merged into LLPR-00007) |
| PCR-00012 | PCR-00012 | PCR-00012 | PCR-00016 | LLPR-00005 | removed (merged into LLPR-00001) |
| PCR-00013 | PCR-00013 | PCR-00013 | PCR-00017 | LLPR-00006 | LLPR-00003 |
| PCR-00014 | PCR-00014 | PCR-00014 | PCR-00022 | LLPR-00008 | LLPR-00004 |
| PCR-00015 | PCR-00015 | PCR-00015 | PCR-00023 | LLPR-00086 | LLPR-00047 |
| PCR-00016 | PCR-00016 | PCR-00016 | PCR-00024 | LLPR-00039 | removed (merged into LLPR-00025) |
| PCR-00017 | PCR-00017 | PCR-00017 | PCR-00025 | LLPR-00090 | LLPR-00051 |
| PCR-00018 | PCR-00018 | PCR-00018 | PCR-00026 | LLPR-00091 | LLPR-00052 |
| PCR-00019 | PCR-00019 | PCR-00019 | PCR-00031 | LLPR-00070 | LLPR-00038 |
| PCR-00020 | PCR-00020 | PCR-00020 | PCR-00032 | LLPR-00071 | LLPR-00039 |
| PCR-00021 | PCR-00021 | PCR-00021 | PCR-00033 | LLPR-00072 | removed (merged into LLPR-00039) |
| PCR-00022 | PCR-00022 | PCR-00022 | PCR-00034 | LLPR-00073 | removed (merged into LLPR-00039) |
| PCR-00023 | PCR-00023 | PCR-00023 | PCR-00036 | LLPR-00075 | removed (merged into LLPR-00039) |
| PCR-00024 | PCR-00024 | PCR-00024 | PCR-00040 | LLPR-00068 | LLPR-00036 |
| PCR-00025 | PCR-00025 | PCR-00025 | PCR-00094 | HLPR-00004 | HLPR-00004 |
| PCR-00026 | PCR-00026 | PCR-00026 | PCR-00095 | LLPR-00023 | LLPR-00011 |
| PCR-00027 | PCR-00027 | PCR-00027 | PCR-00096 | LLPR-00095 | LLPR-00055 |
| PCR-00028 | PCR-00028 | PCR-00028 | PCR-00100 | LLPR-00099 | LLPR-00057 |
| PCR-00029 | PCR-00029 | PCR-00029 | PCR-00101 | LLPR-00029 | LLPR-00016 |
| PCR-00030 | PCR-00030 | PCR-00030 | PCR-00105 | LLPR-00100 | LLPR-00058 |
| PCR-00031 | PCR-00031 | PCR-00031 | PCR-00106 | LLPR-00101 | removed (merged into LLPR-00057) |
| PCR-00032 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00033 | PCR-00032 | PCR-00032 | PCR-00109 | LLPR-00108 | LLPR-00060 |
| PCR-00034 | PCR-00033 | PCR-00033 | PCR-00110 | LLPR-00109 | removed (deleted) |
| PCR-00035 | PCR-00034 | PCR-00034 | PCR-00111 | LLPR-00110 | removed (deleted) |
| PCR-00036 | PCR-00035 | PCR-00035 | PCR-00112 | LLPR-00103 | LLPR-00059 |
| PCR-00037 | PCR-00036 | PCR-00036 | PCR-00115 | LLPR-00106 | removed (merged into LLPR-00054) |
| PCR-00038 | PCR-00037 | PCR-00037 | PCR-00116 | LLPR-00107 | removed (merged into LLPR-00054) |
| PCR-00039 | PCR-00038 | PCR-00038 | PCR-00007 | LLPR-00019 | removed (merged into LLPR-00009) |
| PCR-00040 | PCR-00039 | PCR-00039 | PCR-00014 | LLPR-00013 | removed (merged into LLPR-00007) |
| PCR-00041 | PCR-00040 | PCR-00040 | PCR-00018 | LLPR-00007 | removed (merged into LLPR-00003) |
| PCR-00042 | PCR-00041 | PCR-00041 | PCR-00037 | LLPR-00076 | removed (merged into LLPR-00039) |
| PCR-00043 | PCR-00042 | PCR-00042 | PCR-00097 | LLPR-00096 | removed (merged into LLPR-00055) |
| PCR-00044 | PCR-00043 | PCR-00043 | PCR-00098 | LLPR-00097 | removed (merged into LLPR-00055) |
| PCR-00045 | PCR-00044 | PCR-00044 | PCR-00099 | LLPR-00098 | LLPR-00056 |
| PCR-00046 | PCR-00045 | PCR-00045 | PCR-00005 | LLPR-00002 | removed (merged into LLPR-00001) |
| PCR-00047 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00048 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00049 | PCR-00046 | PCR-00046 | PCR-00114 | LLPR-00105 | removed (merged into LLPR-00059) |
| PCR-00050 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00051 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00052 | PCR-00047 | PCR-00047 | PCR-00029 | LLPR-00092 | LLPR-00053 |
| PCR-00053 | PCR-00048 | PCR-00048 | PCR-00030 | LLPR-00093 | removed (merged into LLPR-00053) |
| PCR-00054 | PCR-00049 | PCR-00049 | PCR-00113 | LLPR-00104 | removed (merged into LLPR-00059) |
| PCR-00055 | PCR-00050 | PCR-00050 | PCR-00107 | LLPR-00102 | removed (merged into LLPR-00057) |
| PCR-00056 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00057 | PCR-00051 | PCR-00051 | PCR-00041 | LLPR-00061 | LLPR-00033 |
| PCR-00058 | PCR-00052 | PCR-00052 | PCR-00042 | LLPR-00062 | removed (merged into LLPR-00033) |
| PCR-00059 | PCR-00053 | PCR-00053 | PCR-00053 | LLPR-00069 | LLPR-00037 |
| PCR-00060 | PCR-00054 | PCR-00054 | PCR-00054 | LLPR-00021 | removed (merged into LLPR-00010) |
| PCR-00061 | PCR-00055 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00062 | PCR-00056 | PCR-00055 | PCR-00055 | LLPR-00067 | LLPR-00035 |
| PCR-00063 | PCR-00057 | PCR-00056 | PCR-00035 | LLPR-00074 | LLPR-00040 |
| PCR-00064 | PCR-00058 | PCR-00057 | PCR-00056 | LLPR-00080 | removed (merged into LLPR-00042) |
| PCR-00065 | PCR-00059 | PCR-00058 | PCR-00038 | LLPR-00077 | LLPR-00041 |
| PCR-00066 | PCR-00060 | PCR-00059 | PCR-00057 | LLPR-00081 | LLPR-00043 |
| PCR-00067 | PCR-00061 | PCR-00060 | PCR-00058 | LLPR-00082 | removed (merged into LLPR-00043) |
| PCR-00068 | PCR-00062 | PCR-00061 | PCR-00059 | LLPR-00083 | LLPR-00044 |
| PCR-00069 | PCR-00063 | PCR-00062 | PCR-00060 | LLPR-00084 | LLPR-00045 |
| PCR-00070 | PCR-00064 | PCR-00063 | PCR-00061 | LLPR-00085 | LLPR-00046 |
| PCR-00071 | PCR-00065 | PCR-00064 | PCR-00039 | LLPR-00078 | removed (merged into LLPR-00040) |
| PCR-00072 | PCR-00066 | PCR-00065 | PCR-00043 | LLPR-00079 | LLPR-00042 |
| PCR-00073 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00074 | PCR-00067 | PCR-00066 | PCR-00019 | LLPR-00026 | LLPR-00013 |
| PCR-00075 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00076 | PCR-00068 | PCR-00067 | PCR-00020 | LLPR-00027 | LLPR-00014 |
| PCR-00077 | PCR-00069 | PCR-00068 | PCR-00021 | removed (deleted) | removed (deleted) |
| PCR-00078 | PCR-00070 | PCR-00069 | PCR-00046 | LLPR-00065 | removed (merged into LLPR-00033) |
| PCR-00079 | PCR-00071 | PCR-00070 | PCR-00049 | LLPR-00066 | removed (merged into LLPR-00033) |
| PCR-00080 | PCR-00072 | PCR-00071 | PCR-00051 | LLPR-00094 | LLPR-00054 |
| PCR-00081 | PCR-00073 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00082 | PCR-00074 | PCR-00072 | PCR-00052 | LLPR-00033 | LLPR-00018 |
| PCR-00083 | PCR-00075 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00084 | PCR-00076 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00085 | PCR-00077 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00086 | PCR-00078 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00087 | PCR-00079 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00088 | PCR-00080 | PCR-00073 | PCR-00071 | LLPR-00041 | LLPR-00025 |
| PCR-00089 | PCR-00081 | PCR-00074 | PCR-00074 | LLPR-00044 | removed (merged into LLPR-00025) |
| PCR-00090 | PCR-00082 | PCR-00075 | PCR-00075 | LLPR-00045 | LLPR-00026 |
| PCR-00091 | PCR-00083 | PCR-00076 | PCR-00076 | LLPR-00046 | removed (merged into LLPR-00026) |
| PCR-00092 | PCR-00084 | PCR-00077 | PCR-00077 | LLPR-00047 | removed (merged into LLPR-00018) |
| PCR-00093 | PCR-00085 | PCR-00078 | PCR-00078 | LLPR-00048 | LLPR-00027 |
| PCR-00094 | PCR-00086 | PCR-00079 | PCR-00079 | LLPR-00049 | removed (merged into LLPR-00027) |
| PCR-00095 | PCR-00087 | PCR-00080 | PCR-00080 | LLPR-00050 | removed (merged into LLPR-00024) |
| PCR-00096 | PCR-00088 | PCR-00081 | PCR-00082 | LLPR-00051 | LLPR-00028 |
| PCR-00097 | PCR-00089 | PCR-00082 | PCR-00084 | LLPR-00053 | removed (merged into LLPR-00027) |
| PCR-00098 | PCR-00090 | PCR-00083 | PCR-00085 | LLPR-00054 | LLPR-00030 |
| PCR-00099 | PCR-00091 | PCR-00084 | PCR-00063 | removed (deleted) | removed (deleted) |
| PCR-00100 | PCR-00092 | PCR-00085 | PCR-00064 | LLPR-00034 | LLPR-00019 |
| PCR-00101 | PCR-00093 | PCR-00086 | PCR-00067 | LLPR-00022 | removed (merged into LLPR-00010) |
| PCR-00102 | PCR-00094 | PCR-00087 | PCR-00068 | LLPR-00037 | LLPR-00022 |
| PCR-00103 | PCR-00095 | PCR-00088 | PCR-00070 | LLPR-00028 | LLPR-00015 |
| PCR-00104 | PCR-00096 | PCR-00089 | PCR-00073 | LLPR-00043 | removed (merged into LLPR-00025) |
| PCR-00105 | PCR-00097 | PCR-00090 | PCR-00086 | LLPR-00055 | removed (merged into LLPR-00030) |
| PCR-00106 | PCR-00098 | PCR-00091 | PCR-00087 | LLPR-00056 | removed (merged into LLPR-00027) |
| PCR-00107 | PCR-00099 | PCR-00092 | PCR-00088 | LLPR-00024 | LLPR-00012 |
| PCR-00108 | PCR-00100 | PCR-00093 | PCR-00089 | LLPR-00057 | removed (merged into LLPR-00024) |
| PCR-00109 | PCR-00101 | PCR-00094 | PCR-00090 | LLPR-00025 | removed (merged into LLPR-00027) |
| PCR-00110 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00111 | PCR-00102 | PCR-00095 | PCR-00091 | LLPR-00058 | LLPR-00031 |
| PCR-00112 | PCR-00103 | PCR-00096 | PCR-00093 | LLPR-00060 | LLPR-00032 |
| PCR-00113 | PCR-00104 | PCR-00097 | PCR-00008 | LLPR-00020 | LLPR-00010 |
| PCR-00114 | PCR-00105 | PCR-00098 | PCR-00108 | LLPR-00038 | LLPR-00023 |
| PCR-00115 | PCR-00106 | PCR-00099 | PCR-00065 | LLPR-00035 | LLPR-00020 |
| PCR-00116 | PCR-00107 | PCR-00100 | PCR-00066 | LLPR-00036 | LLPR-00021 |
| PCR-00117 | PCR-00108 | PCR-00101 | PCR-00072 | LLPR-00042 | removed (merged into LLPR-00025) |
| PCR-00118 | PCR-00109 | PCR-00102 | PCR-00081 | LLPR-00009 | LLPR-00005 |
| PCR-00119 | PCR-00110 | PCR-00103 | PCR-00083 | LLPR-00052 | LLPR-00029 |
| PCR-00120 | PCR-00111 | PCR-00104 | PCR-00062 | HLPR-00006 | HLPR-00006 |
| PCR-00121 | PCR-00112 | PCR-00105 | PCR-00047 | removed (deleted) | removed (deleted) |
| PCR-00122 | PCR-00113 | PCR-00106 | PCR-00092 | LLPR-00059 | removed (merged into LLPR-00032) |
| PCR-00123 | PCR-00114 | PCR-00107 | PCR-00102 | LLPR-00030 | removed (merged into LLPR-00016) |
| PCR-00124 | PCR-00115 | PCR-00108 | PCR-00103 | LLPR-00031 | removed (merged into LLPR-00016) |
| PCR-00125 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00126 | PCR-00116 | PCR-00109 | PCR-00104 | LLPR-00032 | LLPR-00017 |
| PCR-00127 | PCR-00117 | PCR-00110 | PCR-00044 | LLPR-00063 | LLPR-00034 |
| PCR-00128 | PCR-00118 | PCR-00111 | PCR-00045 | LLPR-00064 | removed (merged into LLPR-00034) |
| PCR-00129 | PCR-00119 | PCR-00112 | PCR-00048 | removed (deleted) | removed (deleted) |
| PCR-00130 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00131 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00132 | PCR-00120 | PCR-00113 | PCR-00050 | LLPR-00089 | LLPR-00050 |
| PCR-00133 | PCR-00121 | PCR-00114 | PCR-00027 | LLPR-00087 | LLPR-00048 |
| PCR-00134 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00135 | PCR-00122 | PCR-00115 | PCR-00028 | LLPR-00088 | LLPR-00049 |
| PCR-00136 | PCR-00123 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00137 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00138 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00139 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00140 | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) | removed (deleted) |
| PCR-00141 | PCR-00124 | PCR-00116 | PCR-00069 | LLPR-00040 | LLPR-00024 |
