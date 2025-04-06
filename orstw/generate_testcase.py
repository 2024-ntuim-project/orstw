import sys
from tqdm import tqdm

from orstw.testcase import NewTestcaseV2

if __name__ == "__main__":
    case_id = 8
    each_case_repeat = 200
    for seq_id in tqdm(
        range(each_case_repeat), desc=f"Generating case:{case_id}", file=sys.stdout
    ):
        NewTestcaseV2.get_sample_data(case_id, seq_id)
