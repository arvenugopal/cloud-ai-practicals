# Clean up

Every lab ends with a clean-up step. Each part also has a clean-up kit that finds and deletes everything its labs made, so nothing keeps costing you money.

| Part | See what is left (safe, deletes nothing) | Delete it all |
| --- | --- | --- |
| AWS labs | `make cleanup-plan` | `make nuke`, then type your 12-digit account ID |
| Google Cloud labs | `make cleanup-plan` | `make nuke`, then type your project ID |
| Azure labs | `make cleanup-plan` | `make nuke`, then type your subscription ID |
| AI agent labs, Google Cloud track | `bash gcp/cleanup-track.sh` | `bash gcp/cleanup-track.sh --yes` |
| AI agent labs, AWS track | `bash aws/cleanup-track.sh` | `bash aws/cleanup-track.sh --yes` |
| AI agent labs, Azure track | `bash azure/cleanup-track.sh` | `bash azure/cleanup-track.sh --yes` |

The plan lists each thing it finds with a rough hourly or monthly cost. Delete asks you to type your ID first, then checks that nothing is left and prints **PASS** or what remains.

The last lab of each cloud, lab 12, also shows how to read your bill and look for leftovers in every region:

- [AWS lab 12](aws/labs/12-cleanup-and-bill.md)
- [Google Cloud lab 12](gcp/labs/12-cleanup-and-bill.md)
- [Azure lab 12](azure/labs/12-cleanup-and-bill.md)

A budget alert warns you but does not stop spending. Only clean-up stops the cost.
