import QtQuick
import QtQuick.Layouts
import JASP
import JASP.Controls

Form
{
	id: form
	info: qsTr("Joins two datasets bound to the 'Left dataset' and 'Right dataset' input slots and outputs the joined table as a live workspace tab.")

	VariablesForm
	{
		datasetSlot:		"left"
		preferredHeight:	jaspTheme.smallDefaultVariablesFormHeight
		AvailableVariablesList { name: "leftVariables" }
		AssignedVariablesList
		{
			name:			"leftKey"
			title:			qsTr("Left Join Key")
			singleVariable:	true
		}
	}

	VariablesForm
	{
		datasetSlot:		"right"
		preferredHeight:	jaspTheme.smallDefaultVariablesFormHeight
		AvailableVariablesList { name: "rightVariables" }
		AssignedVariablesList
		{
			name:			"rightKey"
			title:			qsTr("Right Join Key")
			singleVariable:	true
		}
	}

	Group
	{
		title: qsTr("Join Options")
		DropDown
		{
			name:	"how"
			label:	qsTr("Join type")
			values: [
				{ label: qsTr("Inner join"), value: "inner" },
				{ label: qsTr("Left join"),  value: "left"  },
				{ label: qsTr("Right join"), value: "right" },
				{ label: qsTr("Full outer join"), value: "full" }
			]
		}
		TextField
		{
			name:			"outputTitle"
			label:			qsTr("Output dataset title")
			defaultValue:	"Joined Dataset"
		}
		TextField
		{
			name:			"rightSuffix"
			label:			qsTr("Duplicate column suffix")
			defaultValue:	"_right"
		}
		CheckBox
		{
			name:		"attachMatchFlag"
			label:		qsTr("Add 'Has Match' indicator column to Left dataset")
			checked:	false
		}
	}
}
